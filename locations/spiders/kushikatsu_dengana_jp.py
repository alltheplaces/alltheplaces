from typing import Iterable
from urllib.parse import unquote

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.storefinders.canly import CanlySpider

FLAGS = {
    "Uber Eats": Extras.DELIVERY,
    "出前館": Extras.DELIVERY,
    "テイクアウト": Extras.TAKEAWAY,
    "Wi-Fiあり": Extras.WIFI,
    "ランチ定食": Extras.LUNCH,
    "Master": PaymentMethods.MASTER_CARD,
    "交通系電子マネー": PaymentMethods.ICSF,
    "楽天Edy": PaymentMethods.EDY,
    "銀聯カード": PaymentMethods.UNIONPAY,
}


class KushikatsuDenganaJPSpider(CanlySpider):
    name = "kushikatsu_dengana_jp"
    item_attributes = {"brand_wikidata": "Q95556503"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/167/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if feature["openStatus"] != "IS_ALREADY_OPEN":
            return

        # Either "串かつ でんがな" or the "串かつとお酒 でんがな" format, which shares the Wikidata item.
        brand = feature["brand"]["name"]
        item["brand"] = item["name"] = item["extras"]["brand:ja"] = item["extras"]["name:ja"] = brand.replace(" ", "")
        item["branch"] = feature["nameKanji"].removeprefix(brand).strip().removesuffix("店")
        item["website"] = f"https://stores.dengana.jp/detail/{feature['storeCode']}/"
        apply_category(Categories.PUB, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        for cms_item in cms_item_values:
            content = cms_item["content"]
            component = content["componentName"]
            if content["title"] == "外観写真":
                images = [image["img"] for image in content["urlTextImage"]["items"]]
                # Each shop has an exterior (外観) and an interior (内観) photo.
                item["image"] = next((image for image in images if "外観" in unquote(image)), images[0])
            elif component in ("checkBoxComposite", "checkBoxOnOffLabel"):
                for flag in content[component]["items"]:
                    if not flag["checked"]:
                        continue
                    label = flag["text" if component == "checkBoxComposite" else "label"]
                    if tag := FLAGS.get(label):
                        apply_yes_no(tag, item, True)
                    elif content["title"] == "お支払い方法":
                        map_payment(item, label.lower(), PaymentMethods)
        yield item
