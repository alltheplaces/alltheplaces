from locations.categories import Categories, apply_category
from locations.storefinders.stockist import StockistSpider


class TheAflStoreAUSpider(StockistSpider):
    name = "the_afl_store_au"
    item_attributes = {"name": "The AFL Store", "brand": "The AFL Store", "brand_wikidata": "Q117851311"}
    key = "u15982"

    def parse_item(self, item, location):
        for field in location["custom_fields"]:
            if field["name"] == "Store Details":
                item["website"] = field["value"]
                break
        apply_category(Categories.SHOP_SPORTS, item)
        item["branch"] = item.pop("name").removeprefix("AFL Store ")
        yield item
