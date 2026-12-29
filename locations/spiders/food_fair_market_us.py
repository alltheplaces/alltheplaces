from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.freshop import FreshopSpider


class FoodFairMarketUSSpider(FreshopSpider):
    name = "food_fair_market_us"
    item_attributes = {"brand": "Food Fair Market", "brand_wikidata": "Q122080459"}
    app_key = "foodfair_market"

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
