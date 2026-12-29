from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN
from locations.items import Feature
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider


class SmileBrandsUSSpider(WPStoreLocatorSpider):
    name = "smile_brands_us"
    item_attributes = {"brand": "Smile Brands Inc.", "brand_wikidata": "Q108286823"}
    allowed_domains = ["smilebrands.com"]
    days = DAYS_EN

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.DENTIST, item)
        yield item
