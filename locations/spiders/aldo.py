from scrapy import FormRequest, Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

DAYS_FULL = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class AldoSpider(Spider):
    name = "aldo"
    item_attributes = {"brand": "Aldo", "brand_wikidata": "Q2832297"}
    allowed_domains = ["www.aldoshoes.com"]

    async def start(self):
        for country in ["US", "CA"]:
            yield FormRequest(
                url="https://www.aldoshoes.com/apps/store-availability/api/metaobject-store-information",
                formdata={"country": country},
                callback=self.parse,
            )

    def parse(self, response):
        for location in response.json():
            store = location["store_details"]
            item = Feature()
            item["ref"] = store["storeNumber"]
            item["lat"] = store["coordinate_latitude"]
            item["lon"] = store["coordinate_longitude"]
            item["street_address"] = store["street"]
            item["city"] = store["city"]
            item["state"] = store["state"]
            item["postcode"] = store["zip"]
            item["country"] = store["country"]
            item["phone"] = store["phone_number"]
            item["branch"] = store["storeName"].removeprefix("ALDO ")

            oh = OpeningHours()
            for day, day_name in zip(DAYS, DAYS_FULL):
                hours = store["hours"][day_name]
                if not hours:
                    oh.set_closed(day)
                    continue
                open_time, close_time = hours.split(" - ")
                oh.add_range(day, open_time, close_time, time_format="%I:%M%p")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_SHOES, item)
            yield item
