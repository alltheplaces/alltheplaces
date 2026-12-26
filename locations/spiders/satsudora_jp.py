from typing import Iterable

from scrapy.http import Response, TextResponse

from locations.categories import Categories, Extras, Sells, apply_category, apply_yes_no
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider


class SatsudoraJPSpider(CanlySpider):
    name = "satsudora_jp"
    item_attributes = {
        "brand": "サツドラ",
        "brand_wikidata": "Q11304804",
    }
    api_endpoint = "https://api.site.can-ly.com/v2/directories/109/shops/search"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        labels = {label["label"] for label in feature["checkBoxLabel"]["checkBoxLabel"]["items"] if label["checked"]}
        if "ドラッグストア" in labels:
            apply_category(Categories.SHOP_CHEMIST, item)
        elif "調剤薬局" in labels:
            apply_category(Categories.PHARMACY, item)
        else:
            apply_category(Categories.SHOP_CHEMIST, item)
        apply_yes_no(Extras.DUTY_FREE, item, "免税対応店" in labels)

        item["name"] = "サツドラ"
        item["branch"] = feature["nameKanji"].removeprefix("サツドラ").strip()
        item["country"] = "JP"
        if kana := feature["nameKana"]:
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(kana)
        item["website"] = f"https://shop.satudora.co.jp/detail/{feature['storeCode']}/"

        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            composite = content.get("checkBoxComposite")
            if composite is None:
                continue
            keyword = content.get("keyword")
            for service in composite["items"]:
                if not service["checked"]:
                    continue
                text = service["text"]
                if keyword == "shop_service":
                    if text == "第一類医薬品（於 併設調剤薬局）":
                        apply_yes_no(Extras.DISPENSING, item, True)
                    elif text == "駐車場":
                        apply_yes_no(Extras.PARKING, item, True)
                    elif text == "手ぶら便対応※道内定額配送サービス":
                        apply_yes_no(Extras.DELIVERY, item, True)
                    elif text == "コピー機":
                        apply_yes_no(Extras.COPYING, item, True)
                elif keyword == "goods":
                    if text == "酒":
                        apply_yes_no(Sells.ALCOHOL, item, True)
                    elif text == "タバコ":
                        apply_yes_no(Sells.TOBACCO, item, True)
                elif keyword == "pharmacy_service":
                    if text == "駐車場":
                        apply_yes_no(Extras.PARKING, item, True)
                    elif text == "車椅子での来店":
                        apply_yes_no(Extras.WHEELCHAIR, item, True)
                    elif text == "在宅訪問":
                        apply_yes_no(Extras.DELIVERY, item, True)

        yield item
