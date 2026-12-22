from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class GringosMexicanKitchenUSSpider(WPStoreLocatorSpider):
    name = "gringos_mexican_kitchen_us"
    item_attributes = {"brand": "Gringo's Mexican Kitchen", "brand_wikidata": "Q116952793"}
    allowed_domains = ["www.gringostexmex.com"]
    start_urls = [
        "https://www.gringostexmex.com/wp-admin/admin-ajax.php?action=store_search&lat=29.7604267&lng=-95.3698028&autoload=1"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["store"] != feature["city"].rstrip(","):
            item["branch"] = item.pop("name")
        else:
            item["name"] = None
        apply_category(Categories.RESTAURANT, item)
        yield item
