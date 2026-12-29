from typing import Iterable

from parsel import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.super_store_finder import SuperStoreFinderSpider


class MtnDealsZASpider(SuperStoreFinderSpider):
    name = "mtn_deals_za"
    item_attributes = {"brand": "MTN", "brand_wikidata": "Q1813361"}
    allowed_domains = ["mtndeals.co.za"]

    def parse_item(self, item: Feature, location: Selector) -> Iterable[Feature]:
        apply_category(Categories.SHOP_MOBILE_PHONE, item)
        yield item
