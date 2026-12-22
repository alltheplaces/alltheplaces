from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class KitchenConnectionAUSpider(WPStoreLocatorSpider):
    name = "kitchen_connection_au"
    item_attributes = {"brand": "Kitchen Connection", "brand_wikidata": "Q111081406"}
    start_urls = [
        "https://kitchenconnection.com.au/wp-admin/admin-ajax.php?action=store_search&lat=-27.470453&lng=153.026034&max_results=100&search_radius=100&distance_unit=km"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_KITCHEN, item)
        yield item
