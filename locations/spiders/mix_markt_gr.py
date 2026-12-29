from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_GR
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class MixMarktGRSpider(WPStoreLocatorSpider):
    item_attributes = {"brand": "Mix Markt", "brand_wikidata": "Q327854"}
    name = "mix_markt_gr"
    allowed_domains = [
        "www.mixmarkt.gr",
    ]
    days = DAYS_GR

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
