from locations.categories import Categories, apply_category
from locations.storefinders.storemapper import StoremapperSpider


class GuessAUSpider(StoremapperSpider):
    name = "guess_au"
    item_attributes = {"brand": "Guess", "brand_wikidata": "Q2470307"}
    company_id = "7404"

    def parse_item(self, item, location):
        item.pop("email")
        item.pop("website")
        apply_category(Categories.SHOP_CLOTHES, item)
        item["branch"] = item.pop("name")
        yield item
