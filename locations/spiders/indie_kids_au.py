from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class IndieKidsAUSpider(StockInStoreSpider):
    name = "indie_kids_au"
    item_attributes = {"brand": "Indie Kids", "brand_wikidata": "Q117746093"}
    api_site_id = "10103"
    api_widget_id = "110"
    api_widget_type = "product"
    api_origin = "https://www.industriekids.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
