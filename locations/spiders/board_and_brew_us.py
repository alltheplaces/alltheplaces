from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storepoint import StorepointSpider


class BoardAndBrewUSSpider(StorepointSpider):
    name = "board_and_brew_us"
    item_attributes = {"brand": "Board & Brew", "brand_wikidata": "Q110648005"}
    key = "166117680d6ae4"

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removesuffix(" - NOW OPEN")
        apply_category(Categories.FAST_FOOD, item)
        item["extras"]["cuisine"] = "sandwich"
        yield item
