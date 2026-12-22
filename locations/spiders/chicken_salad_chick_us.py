from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class ChickenSaladChickUSSpider(JSONBlobSpider):
    name = "chicken_salad_chick_us"
    item_attributes = {"brand": "Chicken Salad Chick", "brand_wikidata": "Q19720749"}
    start_urls = ["https://www.chickensaladchick.com/api/v2/locations"]
    locations_key = "locations"
    drop_attributes = {"name"}
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["website"] = "https://www.chickensaladchick.com/locations/" + location["path"] + "/"
        oh = OpeningHours()
        for day in location["hours"]:
            if day["open"]:
                oh.add_range(day["day"], day["open"], day["close"])
            else:
                oh.set_closed(day["day"])
        item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        item["extras"]["cuisine"] = "chicken"
        yield item
