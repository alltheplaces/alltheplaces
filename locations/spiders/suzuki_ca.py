from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class SuzukiCASpider(AgileStoreLocatorSpider):
    name = "suzuki_ca"
    item_attributes = {"brand": "Suzuki", "brand_wikidata": "Q181642"}
    allowed_domains = ["www.suzuki.ca"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CAR, item)
        yield item
