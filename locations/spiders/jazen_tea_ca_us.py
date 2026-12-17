from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class JazenTeaCAUSSpider(WPStoreLocatorSpider):
    name = "jazen_tea_ca_us"
    item_attributes = {"brand_wikidata": "Q114989479", "brand": "Jazen Tea"}
    allowed_domains = [
        "www.jazentea.com",
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.CAFE, item)
        yield item
