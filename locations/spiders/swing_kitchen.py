from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SwingKitchenSpider(WPStoreLocatorSpider):
    name = "swing_kitchen"
    item_attributes = {"brand": "Swing Kitchen", "brand_wikidata": "Q116943226"}
    allowed_domains = [
        "www.swingkitchen.com",
    ]
    days = DAYS_DE

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item.pop("addr_full", None)
        item.pop("phone", None)
        apply_category(Categories.FAST_FOOD, item)
        yield item
