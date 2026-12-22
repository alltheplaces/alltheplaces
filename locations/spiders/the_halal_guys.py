from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.stat import StatSpider


class TheHalalGuysSpider(StatSpider):
    name = "the_halal_guys"
    item_attributes = {"brand": "The Halal Guys", "brand_wikidata": "Q10846129"}
    start_urls = ["https://thehalalguys.com/stat/api/locations/search?limit=20000"]

    def post_process_item(self, item: Feature, response: TextResponse, store: dict) -> Iterable[Feature]:
        apply_category(Categories.FAST_FOOD, item)
        yield item
