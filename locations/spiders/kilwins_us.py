from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class KilwinsUSSpider(StockistSpider):
    name = "kilwins_us"
    item_attributes = {"brand": "Kilwins", "brand_wikidata": "Q38250832"}
    key = "map_9q854k63"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        if "Coming Soon" in location["name"]:
            return
        for custom_field in location["custom_fields"]:
            if custom_field["name"] == "View Store Page":
                item["website"] = custom_field["value"]
        if item["name"].startswith("Kilwins SELECT"):
            item["branch"] = item["name"].removeprefix("Kilwins SELECT - ")
            item["name"] = "Kilwins SELECT"
        elif item["name"].startswith("scoops & sweets by Kilwins"):
            item["branch"] = item["name"].removeprefix("scoops & sweets by Kilwins - ")
            item["name"] = "scoops & sweets by Kilwins"
        else:
            item["branch"] = item.pop("name").removeprefix("Kilwins").strip("- ")
        apply_category(Categories.SHOP_CONFECTIONERY, item)
        yield item
