from locations.categories import Categories, apply_category
from locations.storefinders.stockist import StockistSpider


class MintVelvetGBSpider(StockistSpider):
    name = "mint_velvet_gb"
    item_attributes = {"brand": "Mint Velvet", "brand_wikidata": "Q104901572"}
    key = "u10125"

    def parse_item(self, item, location):
        if "Boutique" in item["name"]:
            item["branch"] = item.pop("name")
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
