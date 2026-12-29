from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class SneakyPetesUSSpider(AgileStoreLocatorSpider):
    name = "sneaky_petes_us"
    item_attributes = {"brand": "Sneaky Pete's", "brand_wikidata": "Q7547507"}
    allowed_domains = ["sneakypetes.com"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.FAST_FOOD, item)
        yield item
