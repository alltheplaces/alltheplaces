from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class RocketFizzSpider(WPStoreLocatorSpider):
    name = "rocket_fizz"
    item_attributes = {"brand": "Rocket Fizz", "brand_wikidata": "Q17107987"}
    allowed_domains = ["rocketfizz.com"]
    start_urls = [
        "https://rocketfizz.com/wp-admin/admin-ajax.php?action=store_search&lat=56.130366&lng=-106.346771&max_results=1000&search_radius=10000&autoload=1"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item.pop("name", None)
        apply_category(Categories.SHOP_CONFECTIONERY, item)
        yield item
