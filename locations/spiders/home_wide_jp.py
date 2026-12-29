from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.canly import CanlySpider


class HomeWideJPSpider(CanlySpider):
    name = "home_wide_jp"
    item_attributes = {"operator": "イオン九州", "operator_wikidata": "Q11286217"}
    brand_key = "1190"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["businessStatus"] == "CLOSED_PERMANENTLY":
            return

        name = feature["nameKanji"].removesuffix("店")
        match feature["selectBrand"]["selectBrand"]["selected"]["item"]["brand"]["label"]:
            case "ホームワイド" | "ホームワイドプロ":
                item["name"] = next(
                    p for p in ["ホームワイドプラス", "ホームワイドプロ", "ホームワイド"] if name.startswith(p)
                )
                item["brand"] = "ホームワイド"
                item["brand_wikidata"] = "Q11338438"
                apply_category(Categories.SHOP_DOITYOURSELF, item)
            case "ペット&ガーデン":
                item["name"] = "ホームワイド ペット＆グリーン"
                item["brand"] = "ホームワイド"
                item["brand_wikidata"] = "Q11338438"
                apply_category(Categories.SHOP_PET, item)
            case "ペットワイド":
                item["name"] = item["brand"] = "ペットワイド"
                apply_category(Categories.SHOP_PET, item)
            case "グリーンピクニック":
                item["name"] = item["brand"] = "グリーンピクニック"
                apply_category(Categories.SHOP_GARDEN_CENTRE, item)
        item["branch"] = name.removeprefix(item["name"])
        item["website"] = "https://tenpo.aeon-kyushu.info/homewide/detail/{}/".format(feature["storeCode"])

        yield item
