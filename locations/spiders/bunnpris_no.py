from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

DAYS_NO = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class BunnprisNOSpider(JSONBlobSpider):
    name = "bunnpris_no"
    item_attributes = {"brand": "Bunnpris", "brand_wikidata": "Q1774634"}
    start_urls = ["https://www.bunnpris.no/alle-butikker"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("branch").removeprefix("Bunnpris ")
        item["street_address"] = item.pop("addr_full")
        item["email"] = location["mail"]

        oh = OpeningHours()
        for day, field in zip(DAYS, DAYS_NO):
            if location[f"open_{field}"]:
                oh.add_range(day, location[f"open_{field}"], location[f"closes_{field}"])
            else:
                oh.set_closed(day)
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
