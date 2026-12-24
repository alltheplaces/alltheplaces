from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class NutritionHouseCASpider(StoreifySpider):
    name = "nutrition_house_ca"
    item_attributes = {"name": "Nutrition House", "brand": "Nutrition House", "brand_wikidata": "Q112966431"}
    api_key = "nutrition-house-canada.myshopify.com"
    domain = "https://nutritionhouse.com"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_NUTRITION_SUPPLEMENTS, item)
        item["branch"] = item.pop("name").removeprefix("Nutrition House ")
        yield item
