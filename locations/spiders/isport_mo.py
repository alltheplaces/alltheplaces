from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class IsportMOSpider(StoreifySpider):
    name = "isport_mo"
    item_attributes = {"brand": "iSport"}
    api_key = "isportmo.myshopify.com"
    domain = "https://www.isport.com.mo/"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SPORTS, item)
        yield item
