from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider

BRAND_WIKIDATA = {"フードウェイ": "Q85873370", "ハイマート": "Q11326167"}
BRAND_KANA = {
    "フードウェイ": "フードウェイ",
    "株式会社ミートインハイマート": "カブシキガイシャミートインハイマート",
}
PAYMENT_METHODS = {
    "クレジットカード": PaymentMethods.CREDIT_CARDS,
    "楽天Edy": PaymentMethods.EDY,
    "iD": PaymentMethods.ID,
    "交通系ICカード": PaymentMethods.ICSF,
    "WAON": PaymentMethods.WAON,
    "PayPay": PaymentMethods.PAYPAY,
    "d払い": PaymentMethods.D_BARAI,
    "au PAY": PaymentMethods.AU_PAY,
    "デビットカード": PaymentMethods.DEBIT_CARDS,
    "メルペイ": PaymentMethods.MERPAY,
    "QUICPay": PaymentMethods.QUICPAY,
}


class FoodwayJPSpider(CanlySpider):
    name = "foodway_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/48/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        brand = feature["brand"]["name"]
        store_code = feature["storeCode"]
        item["brand"] = brand.removeprefix("株式会社")
        if wikidata := BRAND_WIKIDATA.get(brand):
            item["brand_wikidata"] = wikidata
        store_name = feature["nameKanji"].removeprefix("生鮮おどろき市場")
        item["branch"] = store_name.removeprefix(brand).strip().removesuffix("店")

        kana = feature["nameKana"]
        # These two shops' kana readings omit part of the branch name.
        if (brand_kana := BRAND_KANA.get(brand)) and kana and store_code not in {"139", "558"}:
            if branch_kana := kana.partition(brand_kana)[2].strip().removesuffix("テン"):
                item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(branch_kana)

        item["website"] = f"https://store.foodway.co.jp/detail/{store_code}/"
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "店舗画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "駐車場":
                    for entry in content["textArea"]["items"]:
                        if (parking := entry["text"].lstrip()).startswith(("有", "無")):
                            apply_yes_no(Extras.PARKING, item, parking.startswith("有"), apply_positive_only=False)
                case "対応キャッシュレス決済":
                    for entry in content["checkBoxComposite"]["items"]:
                        if payment := PAYMENT_METHODS.get(entry["text"]):
                            apply_yes_no(payment, item, entry["checked"])
        yield item
