from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class GelatissimoAUSpider(WPStoreLocatorSpider):
    name = "gelatissimo_au"
    item_attributes = {"brand": "Gelatissimo", "brand_wikidata": "Q105270111"}
    allowed_domains = ["gelatissimo.com.au"]
    start_urls = [
        "https://gelatissimo.com.au/wp-admin/admin-ajax.php?action=store_search&lat=-25.274398&lng=133.775136&max_results=500&search_radius=2500&autoload=1"
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.ICE_CREAM, item)
        yield item
