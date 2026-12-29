from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class GatorsDocksideUSSpider(WPStoreLocatorSpider):
    name = "gators_dockside_us"
    item_attributes = {"brand": "Gator's Dockside", "brand_wikidata": "Q5527467"}
    start_urls = [
        "https://gatorsdockside.com/web/wp-admin/admin-ajax.php?action=store_search&autoload=1&lat=28.5&lng=-81.7"
    ]

    def pre_process_data(self, feature: dict) -> None:
        # The "url" and "email" fields carry the same Baldwin Park Facebook
        # page and head-office emails on almost every record.
        feature.pop("url", None)
        feature.pop("email", None)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removesuffix(" – NOW HIRING")
        if item["branch"] == item.get("city", "").rstrip(","):
            item.pop("branch", None)
        apply_category(Categories.RESTAURANT, item)
        yield item
