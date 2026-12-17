from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class PTerrysUSSpider(WPStoreLocatorSpider):
    name = "p_terrys_us"
    item_attributes = {"brand_wikidata": "Q19903521", "brand": "P. Terry's"}
    allowed_domains = [
        "pterrys.com",
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.FAST_FOOD, item)
        yield item
