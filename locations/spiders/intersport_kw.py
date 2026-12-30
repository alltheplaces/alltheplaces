from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


class IntersportKWSpider(UberallSpider):
    name = "intersport_kw"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    key = "7z6Jd3sldTlXZOWWGrJqBQh1e3RA7t"

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SPORTS, item)
        yield item
