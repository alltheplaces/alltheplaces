from locations.categories import Categories, apply_category
from locations.storefinders.stockist import StockistSpider


class GoVitaAUSpider(StockistSpider):
    name = "go_vita_au"
    item_attributes = {"brand": "Go Vita", "brand_wikidata": "Q126165276"}
    key = "u8710"

    def parse_item(self, item, location):
        apply_category(Categories.SHOP_HEALTH_FOOD, item)
        yield item
