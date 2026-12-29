from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storelocatorwidgets import StoreLocatorWidgetsSpider


class SmithfieldsChickenNBarBQUSSpider(StoreLocatorWidgetsSpider):
    name = "smithfields_chicken_n_bar_b_q_us"
    item_attributes = {
        "brand": "Smithfield's Chicken 'N Bar-B-Q",
        "brand_wikidata": "Q7545474",
    }
    key = "8e459a3692da4d86b17362b89e261ec2"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.RESTAURANT, item)
        yield item
