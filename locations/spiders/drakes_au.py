from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class DrakesAUSpider(WPStoreLocatorSpider):
    name = "drakes_au"
    item_attributes = {"brand": "Drakes", "brand_wikidata": "Q48988077"}
    allowed_domains = ["drakes.com.au"]
    start_urls = [
        "https://drakes.com.au/wp-admin/admin-ajax.php?action=store_search&lat=-34.928499&lng=138.600746&max_results=100&search_radius=500"
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
