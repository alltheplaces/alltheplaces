from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SpanglesUSSpider(WPStoreLocatorSpider):
    name = "spangles_us"
    item_attributes = {"brand": "Spangles", "brand_wikidata": "Q7573095"}
    allowed_domains = ["spanglesinc.com"]
    days = DAYS_EN
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category({"amenity": "fast_food", "cuisine": "burger;ice_cream", "takeaway": "yes"}, item)
        yield item
