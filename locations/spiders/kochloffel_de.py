from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


class KochloffelDESpider(UberallSpider):
    name = "kochloffel_de"
    item_attributes = {"brand": "Kochlöffel", "brand_wikidata": "Q315539"}
    drop_attributes = {"name"}
    key = "eBl6tjXNV9701BugQdZS474CISMcGE"

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        apply_category(Categories.FAST_FOOD, item)
        yield item
