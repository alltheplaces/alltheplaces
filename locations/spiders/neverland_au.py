from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class NeverlandAUSpider(StockInStoreSpider):
    name = "neverland_au"
    item_attributes = {"name": "Neverland", "brand": "Neverland", "brand_wikidata": "Q117747218"}
    api_site_id = "10095"
    api_widget_id = "102"
    api_widget_type = "storelocator"
    api_origin = "https://neverlandstore.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        item["branch"] = item.pop("name")
        yield item
