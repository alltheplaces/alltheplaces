from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storelocatorwidgets import StoreLocatorWidgetsSpider


class CaptainJaysUSSpider(StoreLocatorWidgetsSpider):
    name = "captain_jays_us"
    item_attributes = {"name": "Captain Jay's", "brand": "Captain Jay's", "brand_wikidata": "Q119157361"}
    key = "3c3dd9d2b7bc80dce3f32d4985d28d5a"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.RESTAURANT, item)
        item["branch"] = item.pop("name")
        yield item
