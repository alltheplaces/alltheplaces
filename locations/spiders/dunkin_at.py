from typing import Iterable

from scrapy.http import TextResponse

from locations.hours import DAYS_DE
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider

DUNKIN_SHARED_ATTRIBUTES = {"brand": "Dunkin'", "brand_wikidata": "Q847743"}


class DunkinATSpider(WPStoreLocatorSpider):
    name = "dunkin_at"
    item_attributes = DUNKIN_SHARED_ATTRIBUTES
    allowed_domains = ["dunkin.at"]
    days = DAYS_DE

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("DUNKIN‘ ")
        yield item
