from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SpeedyAutoServiceCASpider(WPStoreLocatorSpider):
    name = "speedy_auto_service_ca"
    item_attributes = {"brand": "Speedy Auto Service", "brand_wikidata": "Q22318193"}
    allowed_domains = ["www.speedy.com"]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        item["branch"] = item.pop("name")
        yield item
