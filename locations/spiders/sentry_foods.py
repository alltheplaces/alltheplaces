from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.freshop import FreshopSpider


class SentryFoodsSpider(FreshopSpider):
    name = "sentry_foods"
    item_attributes = {"brand": "Sentry Foods", "brand_wikidata": "Q7451397"}
    app_key = "sentry_stores"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
