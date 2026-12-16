from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class GreenhalghsGBSpider(WPStoreLocatorSpider):
    name = "greenhalghs_gb"
    item_attributes = {"brand": "Greenhalgh's", "brand_wikidata": "Q99939079"}
    allowed_domains = ["www.greenhalghs.com"]
    days = DAYS_EN
    iseadgg_countries_list = ["GB"]
    search_radius = 315
    max_results = 100
    requires_proxy = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item.pop("addr_full", None)
        item["street_address"] = feature.get("address2")
        item["branch"] = item.pop("name")
        if item["website"] and item["website"].startswith("/"):
            item["website"] = "https://www.greenhalghs.com" + item["website"]

        apply_category(Categories.SHOP_BAKERY, item)

        yield item
