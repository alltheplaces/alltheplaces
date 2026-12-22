from typing import Iterable

from scrapy.http import Response, TextResponse

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider

DETAIL_FLAGS = {
    "現金": PaymentMethods.CASH,
    "クレジットカード": PaymentMethods.CREDIT_CARDS,
    "QRコード決済": "payment:qr_code",
    "交通系電子マネー": PaymentMethods.ICSF,
    "d払い": PaymentMethods.D_BARAI,
    "メルペイ": PaymentMethods.MERPAY,
    "楽天Pay": PaymentMethods.RAKUTEN_PAY,
    "楽天Edy": PaymentMethods.EDY,
    "Jcoin": PaymentMethods.J_COIN_PAY,
    "WeChat Pay": PaymentMethods.WECHAT,
    "nimoca": PaymentMethods.ICSF,
    "駐車場": Extras.PARKING,
    "思いやり駐車場": Extras.PARKING_WHEELCHAIR,
    "多目的トイレ": Extras.TOILETS_WHEELCHAIR,
    "エレベーター": Extras.ELEVATOR,
}


class ShoesILandJPSpider(CanlySpider):
    name = "shoes_i_land_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/44/shops/search"
    item_attributes = {"brand": "シューズ愛ランド", "brand_wikidata": "Q27017145", "name": "シューズ愛ランド"}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # The directory also lists one Skechers outlet, which the skechers spider covers.
        if feature["openStatus"] != "IS_ALREADY_OPEN" or feature["brand"]["name"] != self.item_attributes["brand"]:
            return

        item["branch"] = feature["nameKanji"].split(maxsplit=1)[1].removesuffix("店")
        kana = feature["nameKana"]
        if kana and (branch_kana := kana.partition("　")[2]):
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(branch_kana.removesuffix("テン"))
        item["website"] = f"https://store.shoesiland.com/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_SHOES, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            title = content["title"]
            if title == "FAX":
                item["extras"]["fax"] = content["textArea"]["items"][0]["text"]
            elif title in ("お支払い方法", "お支払い方法の詳細", "施設・サービス"):
                component = content["componentName"]
                is_on_off = component == "checkBoxOnOffLabel"
                label_key = "text" if component == "checkBoxComposite" else "label"
                for flag in content[component]["items"]:
                    label = flag[label_key]
                    if tag := DETAIL_FLAGS.get(label):
                        apply_yes_no(tag, item, flag["checked"], apply_positive_only=not is_on_off)
                    elif not is_on_off and flag["checked"]:
                        map_payment(item, label.upper(), PaymentMethods)
        yield item
