from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class HerfySASpider(AgileStoreLocatorSpider):
    name = "herfy_sa"
    item_attributes = {"brand": "هرفي", "brand_wikidata": "Q5738371"}
    allowed_domains = ["herfy.com"]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["opening_hours"] = None
        apply_category(Categories.FAST_FOOD, item)
        yield item
