from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class EuromobilNLSpider(WPStoreLocatorSpider):
    name = "euromobil_nl"
    item_attributes = {"brand": "Euromobil", "brand_wikidata": "Q1375118"}
    start_urls = [
        "https://europcar.nl/wp-admin/admin-ajax.php?action=store_search&autoload=1&lat=52.2224835&lng=5.4835625"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["email"] = item["website"] = None
        apply_category(Categories.CAR_RENTAL, item)
        yield item
