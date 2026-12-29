from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider

FLAGS = {
    "銀聯（ユニオンペイ）": PaymentMethods.UNIONPAY,
    "楽天Edy": PaymentMethods.EDY,
    "はやかけん": PaymentMethods.ICSF,
    "nimoca": PaymentMethods.ICSF,
    "d払い": PaymentMethods.D_BARAI,
    "メルペイ": PaymentMethods.MERPAY,
    "楽天Pay": PaymentMethods.RAKUTEN_PAY,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
    "auPAY": PaymentMethods.AU_PAY,
    "ALI PAY": PaymentMethods.ALIPAY,
    "We Chat Pay": PaymentMethods.WECHAT,
    "japan tax-free shop": Extras.DUTY_FREE,
    "多目的トイレ": Extras.TOILETS_WHEELCHAIR,
    "授乳室": "baby_feeding=room",
    "免税店": Extras.DUTY_FREE,
    "商品配達": Extras.DELIVERY,
    "自転車パンク修理等": "service:bicycle:repair",
    "工具レンタル": "rental",
    "宅急便受付": Extras.PARCEL_MAIL_IN,
    "各種カード": PaymentMethods.CREDIT_CARDS,
}


class GoodayJPSpider(CanlySpider):
    name = "gooday_jp"
    brand_key = "7"
    item_attributes = {"brand": "グッデイ", "brand_wikidata": "Q11300063", "name": "グッデイ"}

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["businessStatus"] != "OPEN":
            return

        item["branch"] = feature["nameKanji"].removeprefix("ホームセンターグッデイ ").removesuffix("店")
        if kana := feature["searchKeywords"]:
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(kana.removesuffix("テン"))
        item["website"] = f"https://shop.gooday.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            component = content["componentName"]
            if component not in ("checkBoxComposite", "checkBoxOnOffLabel"):
                continue
            for flag in content[component]["items"]:
                if not flag["checked"]:
                    continue
                label = flag["text" if component == "checkBoxComposite" else "label"]
                if tag := FLAGS.get(label):
                    apply_yes_no(tag, item, True)
                elif content["title"] == "お支払い方法":
                    map_payment(item, label.lower(), PaymentMethods)
        yield item
