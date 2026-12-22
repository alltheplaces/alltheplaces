from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class MassivejoesAUSpider(StoreifySpider):
    name = "massivejoes_au"
    item_attributes = {"brand": "MassiveJoes", "brand_wikidata": "Q117746887"}
    api_key = "58d7df-3.myshopify.com"
    domain = "https://mjfitness.au/"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_NUTRITION_SUPPLEMENTS, item)
        yield item
