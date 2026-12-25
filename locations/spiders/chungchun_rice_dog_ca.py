from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class ChungchunRiceDogCASpider(AgileStoreLocatorSpider):
    name = "chungchun_rice_dog_ca"
    item_attributes = {"brand": "Chungchun Rice Dog", "brand_wikidata": "Q115803477"}
    allowed_domains = ["chungchunricedog.ca"]
    requires_proxy = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.FAST_FOOD, item)
        yield item
