import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

# Directory brand: (brand, brand_wikidata, cuisine)
BRANDS = {
    "あみやき亭": ("あみやき亭", "Q11258392", "yakiniku"),
    "あみやき亭Plus": ("あみやき亭Plus", "Q11258392", "yakiniku"),
    "感動の肉と米": ("感動の肉と米", "Q110567861", "yakiniku"),
    "美濃路": ("美濃路", "Q105475681", "yakitori"),
    "みの路": ("みの路", None, "yakitori"),
    "焼肉スエヒロ館": ("焼肉スエヒロ館", None, "yakiniku"),
    "和牛一頭買い焼肉スエヒロ館": ("焼肉スエヒロ館", None, "yakiniku"),
    "レストランスエヒロ館": ("レストランスエヒロ館", None, "steak"),
    "スエヒロレストラン": ("スエヒロレストラン", None, "steak"),
    "ほるたん屋": ("ほるたん屋", None, "yakiniku"),
    "ホルモン青木": ("ホルモン青木", None, "yakiniku"),
    "焼肉食べ放題 感激どんどん": ("感激どんどん", None, "yakiniku"),
    "和牛焼肉ブラックホール": ("ブラックホール", None, "yakiniku"),
    "焼肉食べ放題ブラックホール": ("ブラックホール", None, "yakiniku"),
    "かるび家": ("かるび家", None, "yakiniku"),
    "しゃぶ亭 ふふふ": ("しゃぶ亭ふふふ", None, "shabu-shabu"),
    "黒豚しゃぶしゃぶ 島津": ("島津", None, "shabu-shabu"),
    "すしまみれ": ("すしまみれ", None, "sushi"),
    "鶴松": ("鶴松", None, None),
    "居酒屋 楽市": ("楽市", None, None),
}
FLAGS = {
    "全日ランチ営業": Extras.LUNCH,
    "現金支払い可": PaymentMethods.CASH,
    "現金のみ": PaymentMethods.CASH_ONLY,
    "Mastercardタッチ": PaymentMethods.MASTER_CARD_CONTACTLESS,
    "VISAタッチ": PaymentMethods.VISA_CONTACTLESS,
    "WeChatPay": PaymentMethods.WECHAT,
    "nimoca": PaymentMethods.ICSF,
    "はやかけん": PaymentMethods.ICSF,
}


class AmiyakiTeiJPSpider(CanlySpider):
    name = "amiyaki_tei_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/136/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        _, branch = re.sub(r"（[^）]*OPEN）$", "", feature["nameKanji"]).rsplit(" ", 1)
        if feature["brand"]["name"] == "お肉の工場直売所":
            item["brand"], item["brand_wikidata"] = "あみやき亭", "Q11258392"
            item["name"] = branch
            apply_category(Categories.SHOP_BUTCHER, item)
        else:
            item["brand"], item["brand_wikidata"], cuisine = BRANDS[feature["brand"]["name"]]
            item["name"] = item["brand"]
            # "上野支店" (branch shop) → "上野", but "亀戸本店" (main shop) stays.
            item["branch"] = branch if branch.endswith("本店") else re.sub(r"支?店$", "", branch)
            if feature["brand"]["name"] == "居酒屋 楽市":
                apply_category(Categories.PUB, item)
            else:
                apply_category(Categories.RESTAURANT, item)
            if cuisine:
                apply_category({"cuisine": cuisine}, item)
        item["website"] = f"https://shop.amiyakitei.co.jp/detail/{feature['storeCode']}/"
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            if content["componentName"] != "checkBoxComposite" or content["title"] not in ("お支払い方法", "サービス"):
                continue
            for flag in content["checkBoxComposite"]["items"]:
                if not flag["checked"]:
                    continue
                if tag := FLAGS.get(flag["text"]):
                    apply_yes_no(tag, item, True)
                elif content["title"] == "お支払い方法":
                    map_payment(item, flag["text"].lower(), PaymentMethods)
        yield item
