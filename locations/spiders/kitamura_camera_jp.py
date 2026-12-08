from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class KitamuraCameraJPSpider(CanlySpider):
    name = "kitamura_camera_jp"
    item_attributes = {"brand": "カメラのキタムラ", "brand_wikidata": "Q11294821"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/12/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature.get("openStatus") != "IS_ALREADY_OPEN":
            return

        item["branch"] = feature["nameKanji"].removeprefix("カメラのキタムラ").strip(" 　")
        if kana := feature.get("nameKana"):
            item["extras"]["branch:ja-Hira"] = kana.removeprefix("カメラノキタムラ").strip(" 　")
        item["website"] = f"https://store.kitamura.jp/kitamura/detail/{feature['storeCode']}/"

        apply_category(Categories.SHOP_PHOTO, item)

        yield item
