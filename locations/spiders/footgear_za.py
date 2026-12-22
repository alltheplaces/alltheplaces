from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class FootgearZASpider(WPStoreLocatorSpider):
    name = "footgear_za"
    item_attributes = {"brand": "Footgear", "brand_wikidata": "Q116290280"}
    allowed_domains = ["www.footgear.co.za"]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").replace(self.item_attributes["brand"], "").strip()
        apply_category(Categories.SHOP_SHOES, item)
        yield item
