from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockinstore import StockInStoreSpider


class EqSaddleryAUSpider(StockInStoreSpider):
    name = "eq_saddlery_au"
    item_attributes = {"name": "EQ Saddlery", "brand": "EQ Saddlery", "brand_wikidata": "Q117746041"}
    api_site_id = "10040"
    api_widget_id = "47"
    api_widget_type = "sis"
    api_origin = "https://www.eqsaddlery.com.au"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SPORTS, item)
        item["branch"] = item.pop("name")
        yield item
