from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BiscuitBellyUSSpider(JSONBlobSpider):
    name = "biscuit_belly_us"
    item_attributes = {"brand": "Biscuit Belly"}
    allowed_domains = ["biscuitbelly.com"]
    start_urls = ["https://biscuitbelly.com/api/ordering-api/v1/locations"]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    locations_key = "data"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["street_address"] = item.pop("addr_full")
        item["website"] = f'https://biscuitbelly.com/locations/{feature["slug"]}'
        apply_category(Categories.RESTAURANT, item)
        yield item
