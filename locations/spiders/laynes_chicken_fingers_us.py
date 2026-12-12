from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class LaynesChickenFingersUSSpider(WPStoreLocatorSpider):
    name = "laynes_chicken_fingers_us"
    item_attributes = {
        "brand": "Layne's Chicken Fingers",
        "brand_wikidata": "Q138970746",
    }
    start_urls = [
        "https://www.layneschickenfingers.com/wp-admin/admin-ajax.php?action=store_search&autoload=true&lat=33.173323&lng=-96.838665&max_results=50&search_radius=3000"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").split("–")[-1].strip()
        apply_category(Categories.FAST_FOOD, item)
        yield item
