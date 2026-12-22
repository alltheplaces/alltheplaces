from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class CaderaDESpider(WPStoreLocatorSpider):
    name = "cadera_de"
    item_attributes = {"brand": "Cadera", "brand_wikidata": "Q62086410"}
    allowed_domains = ["cadera.de"]
    days = DAYS_DE

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
