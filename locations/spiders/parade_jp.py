import unicodedata
from typing import Iterable
from urllib.parse import unquote

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

FACILITIES = {"駐車場": Extras.PARKING, "バリアフリートイレ": Extras.TOILETS_WHEELCHAIR}
# The detailed payment methods are logos, named only by their image file names.
PAYMENT_LOGOS = {
    "American Express": PaymentMethods.AMERICAN_EXPRESS,
    "Diners Club": PaymentMethods.DINERS_CLUB,
    "JCB": PaymentMethods.JCB,
    "LINE Pay": PaymentMethods.LINE_PAY,
    "PayPay": PaymentMethods.PAYPAY,
    "VISA": PaymentMethods.VISA,
    "Mastercard": PaymentMethods.MASTER_CARD,
    "銀聯カード": PaymentMethods.UNIONPAY,
    "J-Coin Pay": PaymentMethods.J_COIN_PAY,
    "QUICPay": PaymentMethods.QUICPAY,
    "WAON": PaymentMethods.WAON,
    "WeChat Pay": PaymentMethods.WECHAT,
    "au PAY": PaymentMethods.AU_PAY,
    "d払い": PaymentMethods.D_BARAI,
    "iD": PaymentMethods.ID,
    "nanaco": PaymentMethods.NANACO,
    "メルペイ": PaymentMethods.MERPAY,
    "楽天Edy": PaymentMethods.EDY,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "ICOCA": PaymentMethods.ICOCA,
    "Kitaca": PaymentMethods.KITACA,
    "PASMO": PaymentMethods.PASMO,
    "SUGOCA": PaymentMethods.SUGOCA,
    "Suica": PaymentMethods.SUICA,
}


class ParadeJPSpider(CanlySpider):
    name = "parade_jp"
    item_attributes = {"brand": "パレード", "brand_wikidata": "Q115962540", "name": "パレード"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/177/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # The Skechers outlets are franchise shops already covered by the skechers spider.
        if feature["openStatus"] != "IS_ALREADY_OPEN" or feature["nameKanji"].startswith("スケッチャーズ"):
            return

        item["branch"] = feature["nameKanji"].removeprefix("Parade-パレード-").strip().removesuffix("店")
        item["website"] = f"https://store.parade-shoes.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.SHOP_SHOES, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "外観画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "お支払方法":
                    for entry in content["checkBoxComposite"]["items"]:
                        match entry["text"]:
                            case "クレジットカード":
                                apply_yes_no(PaymentMethods.CREDIT_CARDS, item, entry["checked"])
                            case "交通系電子マネー":
                                apply_yes_no(PaymentMethods.ICSF, item, entry["checked"])
                case "詳細なお支払方法":
                    for entry in content["checkBoxImageWithUrl"]["items"]:
                        file_name = unicodedata.normalize("NFC", unquote(entry["img"].rsplit("/", 1)[-1]))
                        for logo, payment in PAYMENT_LOGOS.items():
                            if file_name.endswith(f"{logo}.webp"):
                                apply_yes_no(payment, item, entry["checked"])
                case "施設・サービス類":
                    for entry in content["checkBoxComposite"]["items"]:
                        if tag := FACILITIES.get(entry["text"]):
                            apply_yes_no(tag, item, entry["checked"], apply_positive_only=False)
        yield item
