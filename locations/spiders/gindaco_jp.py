from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class GindacoJPSpider(CanlySpider):
    name = "gindaco_jp"
    item_attributes = {"brand": "築地銀だこ", "brand_wikidata": "Q11603490"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/7/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["brand"]["name"] != "築地銀だこ" or feature.get("openStatus") != "IS_ALREADY_OPEN":
            return  # directory also lists 銀だこハイボール酒場 and 銀だこ点心酒場 stores

        item["branch"] = feature["nameKanji"].removeprefix("築地銀だこ").strip(" 　")
        item["website"] = f"https://stores.gindaco.com/detail/{feature['storeCode']}/"

        apply_category(Categories.FAST_FOOD, item)

        yield item
