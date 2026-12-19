from typing import Iterable

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.yext_answers import YextAnswersSpider


class LaneBryantUSSpider(YextAnswersSpider):
    name = "lane_bryant_us"
    item_attributes = {"brand": "Lane Bryant", "brand_wikidata": "Q6485350"}
    api_key = "ccfe136898dfe236489c4f9fb0b91ded"
    experience_key = "lane-bryant-locator"

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
