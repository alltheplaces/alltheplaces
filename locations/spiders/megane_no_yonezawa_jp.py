from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

SHOP_NAMES = ["メガネのヨネザワ", "ヨネザワコンタクト", "ヨネザワ補聴器"]


class MeganeNoYonezawaJPSpider(CanlySpider):
    name = "megane_no_yonezawa_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/164/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        name = feature["nameKanji"]
        for shop_name in SHOP_NAMES:
            if name.startswith(shop_name):
                item["brand"], item["brand_wikidata"] = "メガネのヨネザワ", "Q11346113"
                item["name"] = shop_name
                item["branch"] = name.removeprefix(shop_name).strip().removesuffix("店")
                break
        else:
            # A few shops keep their own name, e.g. "田中コンタクト".
            item["name"] = name

        if "補聴器" in name and "メガネ" not in name:
            apply_category(Categories.SHOP_HEARING_AIDS, item)
        else:
            apply_category(Categories.SHOP_OPTICIAN, item)
        item["website"] = f"https://store.yonezawa-web.co.jp/detail/{feature['storeCode']}/"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "外観画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "各種対応":
                    for entry in content["checkBoxComposite"]["items"]:
                        if entry["text"] == "クレジットカード":
                            apply_yes_no(PaymentMethods.CREDIT_CARDS, item, entry["checked"])
        yield item
