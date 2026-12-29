from typing import Iterable

from scrapy.http import Response

from locations.categories import Extras, PaymentMethods, apply_yes_no, map_payment
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

FLAGS = {
    "テイクアウト可": Extras.TAKEAWAY,
    "デリバリー可": Extras.DELIVERY,
    "駐車場有": Extras.PARKING,
    "喫煙可": Extras.SMOKING,
    "無料WiFiあり": Extras.WIFI,
    "車いすで入店可": Extras.WHEELCHAIR,
    "ダイナースクラブ": PaymentMethods.DINERS_CLUB,
    "アメリカン・エキスプレス": PaymentMethods.AMERICAN_EXPRESS,
    "銀聯": PaymentMethods.UNIONPAY,
    "楽天Edy": PaymentMethods.EDY,
    "QUICPay＋": PaymentMethods.QUICPAY,
    "WeChat Pay": PaymentMethods.WECHAT,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "Visaのタッチ決済": PaymentMethods.VISA_CONTACTLESS,
    "d払い": PaymentMethods.D_BARAI,
    "メルペイ": PaymentMethods.MERPAY,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
}


class KuimonoyaWanJPSpider(CanlySpider):
    name = "kuimonoya_wan_jp"
    item_attributes = {"brand": "くいもの屋わん", "brand_wikidata": "Q109653563"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/4/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # The directory also lists the operator's other brands
        if feature["brand"]["name"] != "くいもの屋わん" or feature["openStatus"] != "IS_ALREADY_OPEN":
            return
        item["branch"] = feature["nameKanji"].removeprefix("くいもの屋わん").strip()
        item["website"] = f"https://search.oizumifoods.co.jp/detail/{feature['storeCode']}/"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            if content["componentName"] != "checkBoxComposite":
                continue
            for flag in content["checkBoxComposite"]["items"]:
                if not flag["checked"]:
                    continue
                if flag["text"] == "全席禁煙":
                    apply_yes_no(Extras.SMOKING, item, False, False)
                elif tag := FLAGS.get(flag["text"]):
                    apply_yes_no(tag, item, True)
                elif content["title"] in ("クレジットカード", "電子マネー"):
                    map_payment(item, flag["text"].lower(), PaymentMethods)
        yield item
