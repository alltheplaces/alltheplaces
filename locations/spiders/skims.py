from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class SkimsSpider(StockistSpider):
    name = "skims"
    item_attributes = {"brand": "SKIMS", "brand_wikidata": "Q110778161"}
    key = "u22232"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        # The locator also lists department stores and other retailers that stock SKIMS
        if not item["name"].startswith("SKIMS "):
            return
        item["branch"] = item.pop("name").removeprefix("SKIMS ")
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
