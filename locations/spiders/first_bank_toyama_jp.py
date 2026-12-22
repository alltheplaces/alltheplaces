import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class FirstBankToyamaJPSpider(LocationCloudSpider):
    name = "first_bank_toyama_jp"
    item_attributes = {
        "brand": "富山第一銀行",
        "brand_wikidata": "Q11456838",
        "extras": {"brand:en": "First Bank of Toyama"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/first-bank/api/proxy2/shop/list"
    additional_args = "&category=01.02.03.04"
    website_formatter = "https://pkg.navitime.co.jp/first-bank/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            apply_category(Categories.BANK, item)
        else:
            match source_feature["categories"][0]["code"]:
                case "01":
                    apply_category(Categories.BANK, item)
                    item["extras"]["atm"] = "yes"
                case "02":
                    apply_category(Categories.ATM, item)
                case "03":
                    apply_category(Categories.BANK, item)
                    item["extras"]["atm"] = "no"
                case _:
                    apply_category(Categories.BANK, item)

        item["branch"] = source_feature["name"]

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
                # e.g. "平日9:00～11:30<br>　　　12:30～15:00<br>※11:30～12:30の時間帯は…" or "平日9:00～19:00<br>土・日・祝日10:00～17:00"
                days = []
                for line in re.split(r"<br\s*/?>", text["value"].replace("：", ":")):
                    line = line.strip()
                    if line.startswith("※"):
                        break
                    if prefix := re.match(r"[^\d]*", line).group():
                        if "平日" in prefix:
                            days = DAYS_WEEKDAY
                        else:
                            days = [
                                day for char, day in (("土", "Sa"), ("日", "Su")) if char in prefix.replace("曜日", "")
                            ]
                    if "営業しておりません" in line:
                        for day in days:
                            oh.set_closed(day)
                    for start_time, end_time in re.findall(r"(\d+:\d+)～(\d+:\d+)", line):
                        oh.add_days_range(days, start_time, end_time)

        if source_feature.get("categories") and source_feature["categories"][0]["code"] == "02":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
