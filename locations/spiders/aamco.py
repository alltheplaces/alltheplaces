from locations.categories import Categories, apply_category
from locations.storefinders.storelocatorwidgets import StoreLocatorWidgetsSpider


class AamcoSpider(StoreLocatorWidgetsSpider):
    name = "aamco"
    item_attributes = {"brand": "AAMCO", "brand_wikidata": "Q4649902"}
    key = "m45sMOAZXseR9uy6ezj9BshDPwxMocTD"

    def parse_item(self, item, location):
        item.pop("name", None)
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item
