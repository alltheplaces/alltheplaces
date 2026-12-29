from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MiamiGrillUSSpider(JSONBlobSpider):
    name = "miami_grill_us"
    item_attributes = {"brand": "Miami Grill", "brand_wikidata": "Q6827420"}
    requires_proxy = True
    start_urls = ["https://mymiamigrill.com/wp-json/miamigrill-locations/v1/locations"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if location["comingSoon"]:
            return
        item["ref"] = location["url"].rstrip("/").rsplit("/", 1)[-1]
        if all(hours["open"] == hours["close"] for hours in location["hours"]):
            item["opening_hours"] = "24/7"
        else:
            oh = OpeningHours()
            for hours in location["hours"]:
                oh.add_range(hours["day"], hours["open"], hours["close"], time_format="%I:%M %p")
            item["opening_hours"] = oh
        apply_category(Categories.FAST_FOOD, item)
        yield item
