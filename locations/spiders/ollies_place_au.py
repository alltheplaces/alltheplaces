from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class OlliesPlaceAUSpider(StockistSpider):
    name = "ollies_place_au"
    item_attributes = {"brand": "Ollies Place", "brand_wikidata": "Q126165914"}
    key = "u20939"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_BABY_GOODS, item)
        yield item
