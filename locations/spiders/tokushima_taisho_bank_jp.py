import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class TokushimaTaishoBankJPSpider(LocationCloudSpider):
    name = "tokushima_taisho_bank_jp"
    item_attributes = {
        "brand": "徳島大正銀行",
        "brand_wikidata": "Q83430365",
        "extras": {"brand:en": "Tokushima Taisho Bank", "brand:ja": "徳島大正銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/tokugin/api/proxy2/shop/list"
    additional_args = "&category=01.02.03"
    website_formatter = "https://pkg.navitime.co.jp/tokugin/spot/detail?code={}"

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
                elif text["label"] == "キャッシュサービスコーナー営業時間":
                    oh = atm_hours
                else:
                    continue
                # e.g. "8:00～21:00", "平日：9:00～12:00\n13：00～15：00" or "平　日：8:45～18:00<br>\n土曜日：─<br>\n祝　日：─"
                days = DAYS
                for line in re.split(r"<br\s*/?>|\n", text["value"].replace("：", ":")):
                    if line.startswith("※"):
                        break
                    if prefix := re.match(r"[^\d─]*", line).group().replace("　", "").strip(": "):
                        if prefix == "平日":
                            days = DAYS_WEEKDAY
                        elif prefix == "土曜日":
                            days = ["Sa"]
                        elif prefix == "日曜日":
                            days = ["Su"]
                        else:
                            continue
                    if "─" in line:
                        oh.set_closed(days)
                    for start_time, end_time in re.findall(r"(\d+:\d+)\s*～\s*(\d+:\d+)", line):
                        oh.add_days_range(days, start_time, end_time)

        if source_feature["categories"][0]["code"] == "02":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
