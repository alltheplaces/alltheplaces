from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class AsprodPLSpider(WPStoreLocatorSpider):
    name = "asprod_pl"
    item_attributes = {"brand": "Asprod", "brand_wikidata": "Q111784377"}
    allowed_domains = ["asprod.com.pl"]
    start_urls = [
        "https://asprod.com.pl/wp-admin/admin-ajax.php?action=store_search&autoload=1&lat=53.428544&lng=14.552812&max_results=0"
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item.pop("name")
        item.pop("website")
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
