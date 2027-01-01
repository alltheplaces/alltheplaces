from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class JoeySpider(Spider):
    name = "joey"
    item_attributes = {"brand": "Joey", "brand_wikidata": "Q24191943"}
    allowed_domains = ["joeyrestaurants.kinsta.cloud"]

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://joeyrestaurants.kinsta.cloud/wp-json/wp/v2/locations?per_page=100")

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for location in response.json():
            acf = location["acf"]
            if acf["hide_location"] or acf["coming_soon"]:
                continue
            item = Feature()
            item["ref"] = str(location["id"])
            item["branch"] = acf["title"].removeprefix("JOEY ")
            item["street_address"] = acf["address"]
            item["city"] = acf["city"]
            item["state"] = acf["province_state"]
            item["postcode"] = acf["postal_code"]
            item["country"] = acf["country"]
            item["phone"] = acf["phone"]
            item["email"] = acf["email"]
            item["website"] = f"https://joeyrestaurants.com/locations/{location['slug']}"
            if acf["latitude"]:
                item["lat"] = acf["latitude"]
                item["lon"] = acf["longitude"]
            closes = {entry["day"]: entry["time"] for entry in acf["closing_hours"]}
            oh = OpeningHours()
            for entry in acf["opening_hours"]:
                oh.add_range(entry["day"], entry["time"], closes[entry["day"]], time_format=["%H:%M:%S", "%I:%M %p"])
            item["opening_hours"] = oh
            apply_category(Categories.RESTAURANT, item)
            yield item
