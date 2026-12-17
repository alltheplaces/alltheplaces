from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class SpeedoAUSpider(StockInStoreSpider):
    name = "speedo_au"
    item_attributes = {"brand": "Speedo", "brand_wikidata": "Q1425519"}
    api_site_id = "10058"
    api_widget_id = "65"
    api_widget_type = "sis"
    api_origin = "https://speedo.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
