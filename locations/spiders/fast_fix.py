from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class FastFixSpider(StockistSpider):
    name = "fast_fix"
    item_attributes = {"brand": "Fast-Fix", "brand_wikidata": "Q108411186"}
    key = "map_4q6rn65q"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        for custom_field in location["custom_fields"]:
            if custom_field["name"] == "Hours":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(custom_field["value"])
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
