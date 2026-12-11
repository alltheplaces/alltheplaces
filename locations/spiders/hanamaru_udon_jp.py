import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_JP, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider

FLAGS = {
    "駐車場": Extras.PARKING,
    "テイクアウト": Extras.TAKEAWAY,
    "デリバリーサービス": Extras.DELIVERY,
    "Visa": PaymentMethods.VISA,
    "Mastercard": PaymentMethods.MASTER_CARD,
    "JCB": PaymentMethods.JCB,
    "American Express": PaymentMethods.AMERICAN_EXPRESS,
    "Diners Club": PaymentMethods.DINERS_CLUB,
    "Discover": PaymentMethods.DISCOVER_CARD,
    "交通系": PaymentMethods.ICSF,
    "WAON": PaymentMethods.WAON,
    "nanaco": PaymentMethods.NANACO,
    "楽天Edy": PaymentMethods.EDY,
    "iD": PaymentMethods.ID,
    "QUICPay": PaymentMethods.QUICPAY,
    "PayPay": PaymentMethods.PAYPAY,
    "d払い": PaymentMethods.D_BARAI,
    "au PAY": PaymentMethods.AU_PAY,
    "楽天ペイ（アプリ決済）": PaymentMethods.RAKUTEN_PAY,
    "メルペイ": PaymentMethods.MERPAY,
    "ゆうちょPay": PaymentMethods.YUCHO_PAY,
    "支付宝 Alipay": PaymentMethods.ALIPAY,
    "微信支付 WeChat Pay": PaymentMethods.WECHAT,
}


class HanamaruUdonJPSpider(LocationCloudSpider):
    name = "hanamaru_udon_jp"
    item_attributes = {"brand": "はなまるうどん", "brand_wikidata": "Q11275674"}
    api_endpoint = "https://stores.hanamaruudon.com/hanamaru/api/proxy2/shop/list"
    website_formatter = "https://stores.hanamaruudon.com/hanamaru/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        category = source_feature["categories"][0]
        if category["code"] not in ("01", "02"):
            return  # the same tenant also lists sibling brands of the operator

        item["branch"] = source_feature["name"].removeprefix(category["name"] + " ")
        item["phone"] = f"+81 {source_feature.get('phone')}"

        apply_category(Categories.RESTAURANT, item)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        for flag in detail["flags"].values():
            if flag["label"] in FLAGS:
                apply_yes_no(FLAGS[flag["label"]], item, flag["value"] == "true")

        for column in detail["detailColumns"]:
            for text in column.get("columns", {}).get("text", []):
                if text["label"] != "営業時間":
                    continue
                item["opening_hours"] = oh = OpeningHours()
                # e.g. "9:30-22:00", "【平日】10:00-21:00<br>【土日祝】9:00-21:00" or "10:00-21:00<br>【木】休業"
                for line in re.split(r"<br\s*/?>", text["value"]):
                    label, times = re.match(r"(?:【(.+?)】)?(.*)", line).groups(default="")
                    # e.g. "平日・日祝", "土日祝", "日～木"
                    label = label.replace("祝", "")
                    days = list(DAYS_WEEKDAY) if "平日" in label else []
                    label = label.replace("平日", "")
                    if "～" in label:
                        first, last = DAYS.index(DAYS_JP[label[0]]), DAYS.index(DAYS_JP[label[-1]])
                        days += (DAYS * 2)[first : last + 1 + (7 if last < first else 0)]
                    else:
                        days += [DAYS_JP[char] for char in label if char in DAYS_JP]
                    days = days or DAYS
                    if "休業" in times:
                        oh.set_closed(days)
                    for start_time, end_time in re.findall(r"(\d+:\d+)-(\d+:\d+)", times):
                        oh.add_days_range(days, start_time, end_time)

        yield item
