from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storemapper import StoremapperSpider


class DippinDotsUSSpider(StoremapperSpider):
    name = "dippin_dots_us"
    item_attributes = {"brand": "Dippin' Dots", "brand_wikidata": "Q3029195"}
    company_id = "14171"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.ICE_CREAM, item)
        yield item
