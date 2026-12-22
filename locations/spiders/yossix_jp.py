import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

# Directory brand: (brand_wikidata, category, cuisine)
BRANDS = {
    "や台ずし": ("Q99574019", Categories.PUB, "sushi"),
    "ニパチ": ("Q110384628", Categories.PUB, None),
    "や台や": (None, Categories.PUB, None),
    "これや": (None, Categories.PUB, None),
    "焼とりてっぱん": (None, Categories.PUB, "yakitori"),
    "人氣万両": (None, Categories.PUB, "kushikatsu"),
    "ひとくち餃子の頂": (None, Categories.RESTAURANT, "dumplings"),
    "海老どて食堂": (None, Categories.RESTAURANT, None),
    "華花": (None, Categories.RESTAURANT, "japanese"),
    "玉鋼": (None, Categories.RESTAURANT, "sushi"),
}
FLAGS = {
    "テイクアウト": Extras.TAKEAWAY,
    "UberEats": Extras.DELIVERY,
    "出前館": Extras.DELIVERY,
    "クレジットカード": PaymentMethods.CREDIT_CARDS,
    "交通系電子マネー": PaymentMethods.ICSF,
}


class YossixJPSpider(CanlySpider):
    name = "yossix_jp"
    api_endpoint = "https://api.site.can-ly.com/v2/directories/145/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # Upcoming shops are listed as e.g. "や台ずし 原駅前町 12/18(金)NEW OPEN予定".
        if feature["openStatus"] != "IS_ALREADY_OPEN" or feature["nameKanji"].endswith("予定"):
            return

        brand = feature["brand"]["name"]
        item["brand"] = item["name"] = brand
        item["brand_wikidata"], category, cuisine = BRANDS[brand]
        # や台ずし names its branches "…町" rather than "…店".
        branch = feature["nameKanji"].split(brand, 1)[1]
        item["branch"] = re.sub(r"\S*NEW OPEN$", "", branch).strip().removesuffix("店") or None
        item["website"] = f"https://yossix-shop.com/detail/{feature['storeCode']}/"
        apply_category(category, item)
        if cuisine:
            apply_category({"cuisine": cuisine}, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            if content["title"] == "TOP画像":
                # The first photo is the shop's own; later ones include brand-wide campaign posters.
                item["image"] = content["urlTextImage"]["items"][0]["img"]
            elif content["componentName"] == "checkBoxComposite":
                for flag in content["checkBoxComposite"]["items"]:
                    if flag["checked"] and (tag := FLAGS.get(flag["text"])):
                        apply_yes_no(tag, item, True)
        yield item
