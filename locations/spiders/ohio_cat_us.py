from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class OhioCatUSSpider(WPStoreLocatorSpider):
    name = "ohio_cat_us"
    item_attributes = {"brand_wikidata": "Q115486235", "brand": "Ohio CAT"}
    allowed_domains = [
        "ohiocat.com",
    ]
    start_urls = [
        "https://www.ohiocat.com/wp-admin/admin-ajax.php?action=store_search&lat=39.9625112&lng=-83.0032218&autoload=1"
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_TRADE, item)
        yield item
