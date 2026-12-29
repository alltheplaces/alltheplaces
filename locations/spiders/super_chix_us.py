from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


class SuperChixUSSpider(UberallSpider):
    name = "super_chix_us"
    item_attributes = {"brand": "Super Chix", "brand_wikidata": "Q131281252"}
    key = "jE02uNYKESVoyApZ5mxJbx95uPVv2e"
    drop_attributes = {"name"}

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        if future_opening_date := location.get("futureOpeningDate"):
            item["extras"]["start_date"] = future_opening_date
        apply_category(Categories.FAST_FOOD, item)
        yield item
