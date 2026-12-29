from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class OxfordAUSpider(StockInStoreSpider):
    name = "oxford_au"
    item_attributes = {"name": "Oxford", "brand": "Oxford", "brand_wikidata": "Q117747475"}
    api_site_id = "10078"
    api_widget_id = "85"
    api_widget_type = "cnc"
    api_origin = "https://www.oxfordshop.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        item["branch"] = item.pop("name")
        yield item
