import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class KitaNipponBankJPSpider(LocationCloudSpider):
    name = "kita_nippon_bank_jp"
    item_attributes = {
        "brand": "北日本銀行",
        "brand_wikidata": "Q11401871",
        "extras": {"brand:en": "Kita-Nippon Bank", "brand:ja": "北日本銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/kitagin/api/proxy2/shop/list"
    additional_args = "&category=01.02.03"
    website_formatter = "https://pkg.navitime.co.jp/kitagin/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            return

        if phone := source_feature.get("phone"):
            item["phone"] = phone

        match source_feature["categories"][0]["code"]:
            case "01":
                apply_category(Categories.BANK, item)
                item["extras"]["atm"] = "yes"
            case "02":
                apply_category(Categories.ATM, item)
            case "03":
                apply_category(Categories.OFFICE_FINANCIAL, item)
            case _:
                return

        item["branch"] = source_feature.get("name", "")

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        counter_hours = OpeningHours()
        atm_hours = OpeningHours()
        for column in detail["detailColumns"]:
            for text in column["columns"].get("text", []):
                if text["label"] == "窓口営業時間":
                    oh = counter_hours
                elif text["label"] == "ATM営業時間":
                    oh = atm_hours
                else:
                    continue
                # e.g. "（平日）9:00～11:30、12:30～15:00<br />（土曜）9:00～17:00<br />（祝日）9:00～17:00"
                for day_label, times in re.findall(r"（(.+?)）([^<]+)", text["value"].replace("：", ":")):
                    days = {"平日": DAYS_WEEKDAY, "土曜": ["Sa"], "日曜": ["Su"]}.get(day_label)
                    if days is None:
                        continue
                    for start_time, end_time in re.findall(r"(\d+:\d+)～(\d+:\d+)", times):
                        oh.add_days_range(days, start_time, end_time)

        if source_feature["categories"][0]["code"] == "02":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
