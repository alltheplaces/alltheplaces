from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class ScottishDentalCareGBSpider(AgileStoreLocatorSpider):
    name = "scottish_dental_care_gb"
    allowed_domains = ["scottishdentalcare.co.uk"]
    item_attributes = {"brand": "Scottish Dental Care"}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.DENTIST, item)
        yield item
