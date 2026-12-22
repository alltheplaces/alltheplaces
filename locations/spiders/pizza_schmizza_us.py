from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PizzaSchmizzaUSSpider(JSONBlobSpider):
    name = "pizza_schmizza_us"
    item_attributes = {"brand": "Pizza Schmizza", "brand_wikidata": "Q7199979"}
    start_urls = ["https://schmizza.com/stat/api/locations/search?lng=-122.67&lat=45.52&kilometers=5000&limit=500"]

    def extract_json(self, response: Response) -> list:
        return response.json()["locations"]

    def pre_process_data(self, feature: dict) -> None:
        feature["lat"] = feature["coordinates"][1]
        feature["lon"] = feature["coordinates"][0]
        address = feature.pop("businessAddress")
        if suite := address.pop("suite", None):
            address["streetAddress"] = f"{address['streetAddress']} {suite}"
        feature.update(address)

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        item["website"] = "https://schmizza.com" + location["link"]
        oh = OpeningHours()
        for day, spec in location["hours"].items():
            if spec["status"] == "Closed":
                oh.set_closed(sanitise_day(day))
            else:
                for block in spec["blocks"]:
                    oh.add_range(sanitise_day(day), block["from"], block["to"], "%H%M")
        item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        yield item
