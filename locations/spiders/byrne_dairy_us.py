from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_EN, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class ByrneDairyUSSpider(WPStoreLocatorSpider):
    name = "byrne_dairy_us"
    item_attributes = {"brand": "Byrne Dairy", "brand_wikidata": "Q126673947"}
    start_urls = [
        "https://byrnedairystores.com/wp-admin/admin-ajax.php?action=store_search&autoload=1&lat=43.0494832&lng=-76.1473977"
    ]
    days = DAYS_EN

    def parse_opening_hours(self, feature: dict, days: dict) -> OpeningHours:
        if "24hrs" in feature["hours"]:
            oh = OpeningHours()
            oh.add_days_range(DAYS, "00:00", "23:59")
            return oh
        return super().parse_opening_hours(feature, days)

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
