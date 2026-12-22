from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class ProcolorCollisionUSSpider(WPStoreLocatorSpider):
    name = "procolor_collision_us"
    item_attributes = {"brand_wikidata": "Q120648778", "brand": "ProColor Collision"}
    allowed_domains = [
        "www.procolor.com",
    ]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item
