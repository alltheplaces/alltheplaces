from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class MephistoSpider(StockistSpider):
    name = "mephisto"
    item_attributes = {"brand": "Mephisto", "brand_wikidata": "Q822975"}
    key = "map_63vzj573"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        if not location["filters"]:
            return
        item.pop("name", None)
        apply_category(Categories.SHOP_SHOES, item)
        yield item
