from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class ColdRockAUSpider(WPStoreLocatorSpider):
    name = "cold_rock_au"
    item_attributes = {"brand": "Cold Rock Ice Creamery", "brand_wikidata": "Q2982390"}
    allowed_domains = ["coldrock.com.au"]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if "Coming Soon" in item["name"]:
            return
        if item["name"].startswith("Mobile Van"):
            return
        item["branch"] = item.pop("name")
        item["website"] = feature.get("permalink")
        apply_category(Categories.ICE_CREAM, item)
        yield item
