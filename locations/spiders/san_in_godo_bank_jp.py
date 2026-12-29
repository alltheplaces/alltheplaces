import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_JP, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class SanInGodoBankJPSpider(LocationCloudSpider):
    name = "san_in_godo_bank_jp"
    item_attributes = {
        "brand": "山陰合同銀行",
        "brand_wikidata": "Q11047543",
        "extras": {"brand:en": "San-in Godo Bank", "brand:ja": "山陰合同銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/gogin/api/proxy2/shop/list"
    additional_args = "&category=01.02.04.07.09"
    website_formatter = "https://pkg.navitime.co.jp/gogin/spot/detail?code={}"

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
            case "04" | "07" | "09":
                apply_category(Categories.OFFICE_FINANCIAL, item)
            case _:
                return

        item["branch"] = source_feature.get("name", "")

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]
        texts = {t["label"]: t["value"] for c in detail["detailColumns"] for t in c["columns"].get("text", [])}
        flags = {f["label"]: f["value"] for c in detail["detailColumns"] for f in c["columns"].get("flag", [])}

        apply_yes_no(Extras.PARKING_WHEELCHAIR, item, flags.get("障がい者用駐車場") == "true")

        # e.g. "土曜、日曜、祝日、12/31～1/3"
        closed = [DAYS_JP[day] for day in re.findall(r"([月火水木金土日])曜", texts.get("休業日", ""))]
        lunch = re.findall(r"\d+:\d+", texts.get("昼休業", ""))
        counter_hours = OpeningHours()
        atm_hours = OpeningHours()
        for label, oh in (("営業時間（店舗）", counter_hours), ("営業時間（ATM）", atm_hours)):
            # e.g. "09:00～15:00" or "平日 08:00～21:00<br>土曜 08:00～21:00<br>祝日 08:00～21:00<br><font …>※…"
            for line in re.split(r"<br\s*/?>", texts.get(label, "").replace("：", ":")):
                if line.startswith("平日"):
                    days = DAYS_WEEKDAY
                elif line.startswith("土曜"):
                    days = ["Sa"]
                elif line.startswith("日曜"):
                    days = ["Su"]
                elif line[:1].isdigit():
                    days = [day for day in DAYS if day not in closed]
                else:
                    continue
                ranges = re.findall(r"(\d+:\d+)～(\d+:\d+)", line)
                if oh is counter_hours and lunch and len(ranges) == 1:
                    ranges = [(ranges[0][0], lunch[0]), (lunch[1], ranges[0][1])]
                for start_time, end_time in ranges:
                    oh.add_days_range(days, start_time, end_time)

        if source_feature["categories"][0]["code"] == "02":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
