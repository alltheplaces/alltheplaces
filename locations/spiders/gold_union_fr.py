from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class GoldUnionFRSpider(StockistSpider):
    name = "gold_union_fr"
    item_attributes = {"brand": "GoldUnion", "brand_wikidata": "Q131622916"}
    key = "u20465"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_GOLD_BUYER, item)
        for field in location["custom_fields"]:
            if field["name"].strip() == "Ouverture":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(field["value"].replace("h", ":"), days=DAYS_FR)
        yield item
