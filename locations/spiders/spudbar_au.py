from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storepoint import StorepointSpider


class SpudbarAUSpider(StorepointSpider):
    name = "spudbar_au"
    item_attributes = {"brand": "Spudbar", "brand_wikidata": "Q19589778"}
    key = "1677c7d6b7dce9"

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("SpudBAR ")
        apply_category(Categories.RESTAURANT, item)
        yield item
