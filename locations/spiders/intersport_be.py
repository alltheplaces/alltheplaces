from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.storefinders.woosmap import WoosmapSpider


class IntersportBESpider(WoosmapSpider):
    name = "intersport_be"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    key = "woos-bafe47d1-d313-347a-9b29-20c88e541d10"
    origin = "https://www.intersport.be"

    def parse_item(self, item: Feature, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("INTERSPORT ")

        # "usual" lists closed days alongside a "default" that would reopen them, so use the explicit week
        item["opening_hours"] = OpeningHours()
        weekly_opening = feature["properties"]["weekly_opening"]
        for index, day in enumerate(DAYS, start=1):
            if hours := weekly_opening[str(index)]["hours"]:
                for shift in hours:
                    item["opening_hours"].add_range(day, shift["start"], shift["end"])
            else:
                item["opening_hours"].set_closed(day)

        apply_category(Categories.SHOP_SPORTS, item)
        yield item
