from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class HosselmannDESpider(WPStoreLocatorSpider):
    name = "hosselmann_de"
    item_attributes = {"brand_wikidata": "Q107203160", "brand": "Hosselmann"}
    allowed_domains = [
        "hosselmann.de",
    ]
    iseadgg_countries_list = ["DE"]
    search_radius = 24
    max_results = 50
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
