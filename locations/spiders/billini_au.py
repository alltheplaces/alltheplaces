import re

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class BilliniAUSpider(StockistSpider):
    name = "billini_au"
    item_attributes = {"name": "Billini", "brand": "Billini", "brand_wikidata": "Q117747826"}
    key = "u5133"

    def parse_item(self, item: Feature, location: dict):
        apply_category(Categories.SHOP_CLOTHES, item)
        item["branch"] = item.pop("name").removesuffix(" | NOW OPEN").removeprefix("Billini ")
        if street := item.get("street_address"):
            item["street_address"] = re.sub(r"^temporarily relocated to\s+", "", street, flags=re.IGNORECASE)
        yield item
