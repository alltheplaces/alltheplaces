import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_JP, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class SanJuSanBankJPSpider(LocationCloudSpider):
    name = "san_ju_san_bank_jp"
    item_attributes = {
        "brand": "三十三銀行",
        "brand_wikidata": "Q106781309",
        "extras": {"brand:en": "San ju San Bank", "brand:ja": "三十三銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/33bank/api/proxy2/shop/list"
    additional_args = "&category=01.02.04"
    website_formatter = "https://pkg.navitime.co.jp/33bank/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            return

        if phone := source_feature.get("phone"):
            item["phone"] = phone

        match source_feature["categories"][0]["code"]:
            case "01":
                if (item.get("addr_full") or "").endswith("内）"):
                    # Branch run from another branch's office, which is already emitted.
                    return
                apply_category(Categories.BANK, item)
                item["extras"]["atm"] = "yes"
            case "02":
                apply_category(Categories.OFFICE_FINANCIAL, item)
            case "04":
                apply_category(Categories.ATM, item)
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
                if text["label"] == "営業時間":
                    oh = counter_hours
                elif text["label"] == "ATM利用時間":
                    oh = atm_hours
                else:
                    continue
                # e.g. "平日：9:00～15:00<br>土曜：-<br>日祝：-", "火曜～金曜：8:30～21:00", "平日 　 9：00～17：00（水曜定休）"
                for line in re.split(r"<br\s*/?>", text["value"].replace("：", ":")):
                    line = line.strip()
                    if line.startswith(("※", "＜", "<", "ただし")):
                        break
                    prefix, times = re.match(r"([^\d:\-－]*)[:\s]*(.*)", line).groups()
                    prefix = prefix.replace("祝日", "").replace("祝", "").replace("曜日", "").replace("曜", "")
                    if "平日" in prefix:
                        days = [
                            day
                            for day in DAYS_WEEKDAY
                            if day not in [DAYS_JP[c] for c in re.findall(r"([月火水木金])曜定休", line)]
                        ]
                    elif "～" in prefix:
                        days = DAYS[DAYS.index(DAYS_JP[prefix[0]]) : DAYS.index(DAYS_JP[prefix[-1]]) + 1]
                    else:
                        days = [DAYS_JP[char] for char in prefix if char in DAYS_JP]
                    if ranges := re.findall(r"(\d+:\d+)[～-](\d+:\d+)", times):
                        for start_time, end_time in ranges:
                            oh.add_days_range(days, start_time, end_time)
                    elif times:
                        for day in days:
                            oh.set_closed(day)

        if source_feature["categories"][0]["code"] == "04":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
