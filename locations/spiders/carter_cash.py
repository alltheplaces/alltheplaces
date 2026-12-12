from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.woosmap import WoosmapSpider


class CarterCashSpider(WoosmapSpider):
    name = "carter_cash"
    item_attributes = {"brand": "Carter-Cash", "brand_wikidata": "Q141690954"}
    requires_proxy = True

    key = "woos-23ece6bb-46e6-3ddd-ac2f-10533960565b"
    origin = "https://www.carter-cash.com"
    # Test entries present in the Woosmap backend: "chez cashy", "Test TURIN", "Magasin test compteurs", "fdfsdfs"
    test_store_ids = {"546", "705", "777", "845"}

    def parse_item(self, item: Feature, feature: dict) -> Iterable[Feature]:
        properties = feature["properties"]
        if properties["user_properties"]["state"] != "open" or properties["store_id"] in self.test_store_ids:
            return
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item
