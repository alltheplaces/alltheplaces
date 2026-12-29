from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class SportscraftSpider(StockistSpider):
    name = "sportscraft"
    item_attributes = {"brand": "Sportscraft", "brand_wikidata": "Q7579966"}
    key = "map_93wpxmnq"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_CLOTHES, item)
        item["opening_hours"] = OpeningHours()
        for field in location["custom_fields"]:
            day = field["name"].removesuffix(" hours")
            if day in DAYS_FULL:
                item["opening_hours"].add_ranges_from_string(f'{day} {field["value"]}')
        yield item
