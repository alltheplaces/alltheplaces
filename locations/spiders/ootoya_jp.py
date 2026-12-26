from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class OotoyaJPSpider(CanlySpider):
    name = "ootoya_jp"
    item_attributes = {"brand": "大戸屋", "brand_wikidata": "Q11435522"}
    brand_key = "522"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # The Canly directory is global; this spider covers Japan only.
        if not (24 < float(feature["latitude"]) < 46 and 122 < float(feature["longitude"]) < 146.5):
            return

        item["branch"] = feature["nameKanji"].removeprefix("大戸屋").strip()
        item["website"] = f"https://store.ootoya.com/detail/{feature['storeCode']}"

        apply_category(Categories.RESTAURANT, item)

        yield item
