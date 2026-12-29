import scrapy

from locations.categories import Categories, Vending, add_vending, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.spiders.costa_coffee import CostaCoffeeSpider


class CostaCoffeePLSpider(scrapy.Spider):
    name = "costa_coffee_pl"
    allowed_domains = ["costacoffee.pl"]
    start_urls = ["https://www.costacoffee.pl/api/cf/?content_type=storeLocatorStore&limit=1000"]
    custom_settings = {"ROBOTSTXT_OBEY": False}  # robots.txt is a HTML 404 page, ignore to suppress errors

    def parse(self, response):
        data = response.json()
        types = {entry["sys"]["id"]: entry["fields"]["name"] for entry in data["includes"]["Entry"]}
        for store in data["items"]:
            properties = {
                "name": store["fields"]["cmsLabel"],
                "addr_full": store["fields"]["storeAddress"],
                "ref": store["sys"]["id"],
                "lat": store["fields"]["location"]["lat"],
                "lon": store["fields"]["location"]["lon"],
                "opening_hours": OpeningHours(),
            }

            for day_name in list(map(str.lower, DAYS_FULL)):
                opening_time = store["fields"].get(f"{day_name}Opening")
                closing_time = store["fields"].get(f"{day_name}Closing")
                if not opening_time or not closing_time:
                    continue
                properties["opening_hours"].add_range(day_name.title(), opening_time, closing_time)

            item = Feature(**properties)
            if types[store["fields"]["storeType"]["sys"]["id"]] == "Costa Express":
                item.update(CostaCoffeeSpider.COSTA_EXPRESS)
                apply_category(Categories.VENDING_MACHINE, item)
                add_vending(Vending.COFFEE, item)
            else:
                item.update(CostaCoffeeSpider.COSTA)
                apply_category(Categories.CAFE, item)
            yield item
