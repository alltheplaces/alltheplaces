from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature, set_planned
from locations.spiders.shahs_halal_food_us import ShahsHalalFoodUSSpider


class ShahsHalalFoodGBSpider(ShahsHalalFoodUSSpider):
    name = "shahs_halal_food_gb"
    allowed_domains = ["shahshalalfood.co.uk"]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name", None)
        if item["branch"].endswith(" (Coming Soon)"):
            item["branch"] = item["branch"].removesuffix(" (Coming Soon)")
            set_planned(item)
        apply_category(Categories.FAST_FOOD, item)
        yield item
