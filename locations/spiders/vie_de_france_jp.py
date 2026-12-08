from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

BRANDS = {
    "ヴィ・ド・フランス": ("ヴィ・ド・フランス", "Q7928249"),
    "ヴィ・ド・フランス　レーヴドパリ": ("ヴィ・ド・フランス", "Q7928249"),
    "デリ＆ブレッド": ("ヴィ・ド・フランス", "Q7928249"),
    "デリフランス": ("デリフランス", "Q5320229"),
    "サンブーランジュリ": ("サンブーランジュリ", None),
    "赤羽あんこ": ("赤羽あんこ", None),
}
# Longest first, so "VIE DE FRANCE Café" isn't cut at "VIE DE FRANCE".
NAME_PREFIXES = (
    "Deli & Bread VIE DE FRANCE",
    "Deli & Roux VIE DE FRANCE",
    "VIE DE FRANCE Rêve de Paris",
    "VIE DE FRANCE Café",
    "VIE DE FRANCE Cafe",
    "VIE DE FRANCE",
    "Delifrance",
    "SunBoulangerie",
    "赤羽あんこ",
)
PAYMENT_METHODS = {
    "Alipay": PaymentMethods.ALIPAY,
    "PayPay": PaymentMethods.PAYPAY,
    "PiTaPa": PaymentMethods.PITAPA,
    "QUICPay": PaymentMethods.QUICPAY,
    "UnionPay": PaymentMethods.UNIONPAY,
    "WAON": PaymentMethods.WAON,
    "WeChatPay": PaymentMethods.WECHAT,
    "au PAY": PaymentMethods.AU_PAY,
    "d払い": PaymentMethods.D_BARAI,
    "iD": PaymentMethods.ID,
    "nanaco": PaymentMethods.NANACO,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
    "クレジットカード": PaymentMethods.CREDIT_CARDS,
    "メルペイ": PaymentMethods.MERPAY,
    "交通系電子マネー": PaymentMethods.ICSF,
    "楽天Edy": PaymentMethods.EDY,
    "楽天Pay": PaymentMethods.RAKUTEN_PAY,
}
SERVICES = {
    "フリー Wi-Fi": Extras.WIFI,
    "客席充電コンセント": "socket:nema_1_15",
    "客席USBポート": "socket:device:USB-C",
}


class VieDeFranceJPSpider(CanlySpider):
    name = "vie_de_france_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/47/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        name = feature["nameKanji"].strip()
        # Shops due to close soon are named like "平塚店(12/15閉店予定)".
        if "閉店" in name:
            return

        item["brand"], item["brand_wikidata"] = BRANDS[feature["brand"]["name"]]
        item["name"] = item["brand"]
        for prefix in NAME_PREFIXES:
            if name.startswith(prefix):
                item["branch"] = name.removeprefix(prefix).strip().removesuffix("店") or None
                break
        item["website"] = f"https://shop.viedefrance.co.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_BAKERY, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "TOP画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "決済方法":
                    for entry in content["checkBoxComposite"]["items"]:
                        if payment := PAYMENT_METHODS.get(entry["text"]):
                            apply_yes_no(payment, item, entry["checked"])
                case "対応サービス":
                    for entry in content["checkBoxOnOffLabel"]["items"]:
                        if entry["label"] == "禁煙" and entry["checked"]:
                            apply_yes_no(Extras.SMOKING, item, False, apply_positive_only=False)
                        elif tag := SERVICES.get(entry["label"]):
                            apply_yes_no(tag, item, entry["checked"])
        yield item
