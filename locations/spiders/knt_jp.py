from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

BRAND_WIKIDATA = {"クラブツーリズム": "Q11299045", "近畿日本ツーリスト": "Q11638632"}


class KntJPSpider(CanlySpider):
    name = "knt_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/16/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # Shops due to close keep IS_ALREADY_OPEN until then, with 閉業 (closing) in the name.
        if feature["openStatus"] != "IS_ALREADY_OPEN" or "閉業" in feature["nameKanji"]:
            return

        item["brand"] = item["name"] = feature["brand"]["name"]
        item["brand_wikidata"] = BRAND_WIKIDATA[item["brand"]]
        # Renamed shops carry their old name in brackets: "<brand> <branch>店（旧 近畿日本ツーリスト <branch>店）".
        item["branch"] = feature["nameKanji"].removeprefix(item["brand"]).partition("（")[0].strip().removesuffix("店")
        item["website"] = f"https://tempo.knt.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "店舗画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "サービス＆特色":
                    for entry in content["checkBoxComposite"]["items"]:
                        match entry["text"]:
                            case "駐車場":
                                apply_yes_no(Extras.PARKING, item, entry["checked"], apply_positive_only=False)
                            case "バリアフリー出入口":
                                apply_yes_no(Extras.WHEELCHAIR, item, entry["checked"])
        yield item
