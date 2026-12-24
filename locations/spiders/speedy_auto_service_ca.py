from typing import Iterable

from scrapy.http import TextResponse
from scrapy.settings.default_settings import RETRY_HTTP_CODES

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SpeedyAutoServiceCASpider(WPStoreLocatorSpider):
    name = "speedy_auto_service_ca"
    item_attributes = {"brand": "Speedy Auto Service", "brand_wikidata": "Q22318193"}
    # The default autoload request stops at 50 stores.
    start_urls = [
        "https://www.speedy.com/wp-admin/admin-ajax.php?lang=en-ca&action=store_search"
        "&lat=45.668896&lng=-73.872875&max_results=120&search_radius=25000"
    ]
    # The locator sometimes returns HTTP 202 without the JSON store list.
    custom_settings = {"RETRY_HTTP_CODES": RETRY_HTTP_CODES + [202]}
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        item["branch"] = item.pop("name")
        yield item
