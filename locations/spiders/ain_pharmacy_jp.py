from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

# Pharmacy chains Ain took over and still runs under their own names; the rest are single pharmacies.
CHAINS = {"さくら薬局", "ファーマシィ薬局", "しなの薬局"}
FLAGS = {
    "駐車場": Extras.PARKING,
    "車椅子対応": Extras.WHEELCHAIR,
    "車椅子トイレ": Extras.TOILETS_WHEELCHAIR,
    "Wi-Fi": Extras.WIFI,
    "キッズスペース": Extras.KIDS_AREA,
    "クレジットカード": PaymentMethods.CREDIT_CARDS,
    "デビットカード": PaymentMethods.DEBIT_CARDS,
    "交通系ICカード": PaymentMethods.ICSF,
    "QUICPay+": PaymentMethods.QUICPAY,
    "WeChatPay": PaymentMethods.WECHAT,
    "d払い": PaymentMethods.D_BARAI,
    "メルペイ": PaymentMethods.MERPAY,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "楽天Edy": PaymentMethods.EDY,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
    "銀行Pay": PaymentMethods.BANK_PAY,
}


class AinPharmacyJPSpider(CanlySpider):
    name = "ain_pharmacy_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/178/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        name, _, branch = feature["nameKanji"].partition(" ")
        item["name"] = name
        item["branch"] = branch.removesuffix("店") or None
        if name == "アイン薬局":
            item["brand"], item["brand_wikidata"] = "アイン薬局", "Q11282518"
        elif name in CHAINS:
            item["brand"] = name
        item["website"] = f"https://store.ainj.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.PHARMACY, item)
        apply_yes_no("dispensing", item, True)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            component = content["componentName"]
            if content["title"] == "TOP画像":
                item["image"] = content["urlTextImage"]["items"][0]["img"]
            elif content["title"] in ("設備等", "現金以外のお支払い方法", "電子マネー・QR決済"):
                for flag in content[component]["items"]:
                    if not flag["checked"]:
                        continue
                    label = flag["text" if component == "checkBoxComposite" else "label"]
                    if tag := FLAGS.get(label):
                        apply_yes_no(tag, item, True)
                    elif content["title"] == "電子マネー・QR決済":
                        map_payment(item, label.lower(), PaymentMethods)
        yield item
