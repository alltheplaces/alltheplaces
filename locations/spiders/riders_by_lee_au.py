from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class RidersByLeeAUSpider(StockInStoreSpider):
    name = "riders_by_lee_au"
    item_attributes = {"brand": "Riders by Lee", "brand_wikidata": "Q117747538"}
    api_site_id = "10057"
    api_widget_id = "64"
    api_widget_type = "sis"
    api_origin = "https://ridersbylee.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
