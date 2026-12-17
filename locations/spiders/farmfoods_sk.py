from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_SK
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class FarmfoodsSKSpider(WPStoreLocatorSpider):
    name = "farmfoods_sk"
    item_attributes = {"brand_wikidata": "Q116867227", "brand": "FARMFOODS"}
    allowed_domains = [
        "predajne.farmfoods.sk",
    ]
    days = DAYS_SK

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
