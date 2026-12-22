import json
import re
import unicodedata
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider

TIME_RANGE = re.compile(r"(\d{1,2}):(\d{2})[-~](\d{1,2}):(\d{2})")


class AcomJPSpider(LocationCloudSpider):
    name = "acom_jp"
    item_attributes = {"brand": "アコム", "brand_wikidata": "Q4674469"}
    api_endpoint = "https://store.acom.co.jp/acomnavi/api/proxy2/shop/list"
    website_formatter = "https://store.acom.co.jp/acomnavi/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:

        item["branch"] = source_feature["name"].removesuffix("むじんくんコーナー")
        item["extras"]["branch:ja-Hira"] = source_feature.get("ruby")

        apply_category(Categories.SHOP_MONEY_LENDER, item)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        texts = {
            text["label"]: unicodedata.normalize("NFKC", text["value"])
            for column in detail["detailColumns"]
            for text in column["columns"].get("text", [])
        }
        flags = {flag["label"]: flag["value"] == "true" for flag in detail["flags"].values()}

        oh = OpeningHours()
        for label, days in (("平日営業時間", DAYS_WEEKDAY), ("土曜営業時間", ["Sa"]), ("日・祝営業時間", ["Su"])):
            if match := TIME_RANGE.fullmatch(texts[label]):
                oh.add_days_range(days, f"{match[1]}:{match[2]}", f"{match[3]}:{match[4]}")
        item["opening_hours"] = oh

        apply_yes_no(Extras.ATM, item, flags["ATMで借り入れ・返済ができる"])
        if flags["ATMで借り入れ・返済ができる"]:
            atm_hours = OpeningHours()
            if flags["ATM24時間"]:
                atm_hours.add_days_range(DAYS, "00:00", "23:59")
            elif match := TIME_RANGE.match(texts.get("ATM 営業時間", "")):
                # ATMs open past midnight give closing times such as 26:00
                atm_hours.add_days_range(DAYS, f"{match[1]}:{match[2]}", f"{int(match[3]) % 24}:{match[4]}")
            if atm_opening_hours := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm_opening_hours

        apply_yes_no(Extras.PARKING, item, flags["駐車場あり"])
        apply_yes_no(Extras.WHEELCHAIR, item, flags["店舗入口の段差が解消されている"])

        yield item
