from typing import Iterable

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider

FLAGS = {
    "00002": Extras.PARKING,
    "00011": Extras.DUTY_FREE,
    "00062": Extras.TOILETS,
    "00058": PaymentMethods.CONTACTLESS,
    "00059": PaymentMethods.PAYPAY,
    "00060": PaymentMethods.AU_PAY,
    "00061": PaymentMethods.D_BARAI,
    "00063": PaymentMethods.CREDIT_CARDS,
    "00064": PaymentMethods.DEBIT_CARDS,
}


class MeganeIchibaJPSpider(LocationCloudSpider):
    name = "megane_ichiba_jp"
    item_attributes = {"brand": "眼鏡市場", "brand_wikidata": "Q11343506", "name": "眼鏡市場"}
    api_endpoint = "https://shop.meganeichiba.jp/meganeichiba/api/proxy2/shop/list"
    additional_args = "&add=detail"
    website_formatter = "https://shop.meganeichiba.jp/meganeichiba/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = source_feature["name"].removesuffix("店")
        item["phone"] = source_feature["phone"]
        for detail in source_feature["details"]:
            for flag in detail["flags"]:
                if tag := FLAGS.get(flag["code"]):
                    apply_yes_no(tag, item, flag["value"])
            for text in detail["texts"]:
                if text["code"] == "00068":
                    for card in text["value"].split(","):
                        map_payment(item, card.replace("_", " "), PaymentMethods)
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
