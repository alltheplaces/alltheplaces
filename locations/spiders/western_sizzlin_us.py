from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider

BRANDS = {
    "Western Sizzlin Steakhouse": {"brand": "Western Sizzlin'", "brand_wikidata": "Q7988295"},
    "Wood Grill Buffet": {"brand": "Wood Grill Buffet"},
    "Great American Buffet": {"brand": "Great American Buffet"},
    "Cattleman Stampede": {"brand": "Cattleman Stampede"},
    "Quincy’s Family Steakhouse": {"brand": "Quincy's Family Steakhouse"},
}


class WesternSizzlinUSSpider(WPStoreLocatorSpider):
    name = "western_sizzlin_us"
    allowed_domains = ["western-sizzlin.com"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item.update(BRANDS[item["name"]])
        if item["brand"] == "Western Sizzlin'":
            item.pop("name", None)
        apply_category(Categories.RESTAURANT, item)
        yield item
