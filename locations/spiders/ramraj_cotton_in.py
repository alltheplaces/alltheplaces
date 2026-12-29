import re

from locations.categories import Categories, apply_category
from locations.storefinders.storelocatorwidgets import StoreLocatorWidgetsSpider


class RamrajCottonINSpider(StoreLocatorWidgetsSpider):
    name = "ramraj_cotton_in"
    item_attributes = {"name": "Ramraj Cotton", "brand": "Ramraj Cotton", "brand_wikidata": "Q119161281"}
    key = "2b4c1b15c69f161d98d09c413f287c69"

    def parse_item(self, item, location):
        item["addr_full"] = re.sub(r"\s+", " ", item["addr_full"])
        item["branch"] = item.pop("name")
        for key in ("lat", "lon"):
            if match := re.fullmatch(r"(\d+)°(\d+)'(\d+(?:\.\d+)?)", str(item[key])):
                degrees, minutes, seconds = map(float, match.groups())
                item[key] = degrees + minutes / 60 + seconds / 3600
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
