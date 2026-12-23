from locations.categories import Categories, apply_category
from locations.storefinders.storerocket import StoreRocketSpider


class Barre3Spider(StoreRocketSpider):
    name = "barre3"
    item_attributes = {"brand": "Barre3", "brand_wikidata": "Q120601241"}
    storerocket_id = "jN49m3n4Gy"

    def parse_item(self, item, location):
        item["branch"] = item.pop("name")
        apply_category(Categories.GYM, item)
        yield item
