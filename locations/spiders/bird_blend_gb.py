from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class BirdBlendGBSpider(StockistSpider):
    name = "bird_blend_gb"
    item_attributes = {"brand": "Bird & Blend Tea Co", "brand_wikidata": "Q116985265"}
    key = "map_9q94xv43"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_TEA, item)
        for field in location["custom_fields"]:
            if field["name"] == "Opening Hours":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(
                    field["value"].partition("Please note")[0].replace("/", ";")
                )
        yield item
