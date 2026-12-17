from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class ReformhausBacherDESpider(WPStoreLocatorSpider):
    name = "reformhaus_bacher_de"
    item_attributes = {"brand_wikidata": "Q19816424", "brand": "Reformhaus Bacher"}
    allowed_domains = [
        "www.reformhaus-bacher.de",
    ]
    days = DAYS_EN
    start_urls = [
        "https://www.reformhaus-bacher.de/wp-admin/admin-ajax.php?action=store_search&lat=51.165691&lng=10.451526&max_results=200&search_radius=10000&distance_unit=km"
    ]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_HEALTH_FOOD, item)
        yield item
