from scrapy import Spider
from scrapy.http import HtmlResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class NationsGiantHamburgersUSSpider(Spider):
    name = "nations_giant_hamburgers_us"
    item_attributes = {"brand": "Nation's Giant Hamburgers", "brand_wikidata": "Q17061887"}
    start_urls = ["https://nationsrestaurants.com/locations"]

    def parse(self, response: HtmlResponse):
        for location in response.css("div.card-locations"):
            item = Feature()
            item["ref"] = location.attrib["data-order"].split("/")[-1].split("?")[0]
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-lng"]

            address = location.css("a[href*='google.com/maps'] span::text").getall()
            if len(address) == 2:
                item["street_address"] = address[0].strip()
                city, state, postcode = address[1].split(",")
                item["city"] = city.strip()
                item["state"] = state.strip()
                item["postcode"] = postcode.strip()

            name = location.css("div.card-header span::text").get("").strip()
            if name and item.get("city") and name != item["city"]:
                item["branch"] = name

            item["phone"] = location.css("a[href^='tel:'] span::text").get()

            hours = [h.strip() for h in location.css("div.card-hours li ::text").getall() if h.strip()]
            if hours == ["Open 24/7"]:
                item["opening_hours"] = "24/7"
            elif hours:
                item["opening_hours"] = OpeningHours()
                for line in hours:
                    item["opening_hours"].add_ranges_from_string(line.replace("–", "-"))

            apply_category(Categories.FAST_FOOD, item)

            yield item
