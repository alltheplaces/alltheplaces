from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class PharmasaveAUSpider(WPStoreLocatorSpider):
    name = "pharmasave_au"
    item_attributes = {"brand": "PharmaSave", "brand_wikidata": "Q63367906"}
    allowed_domains = ["www.pharmasave.com.au"]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.PHARMACY, item)
        yield item
