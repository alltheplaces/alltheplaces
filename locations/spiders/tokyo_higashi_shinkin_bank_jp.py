import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class TokyoHigashiShinkinBankJPSpider(LocationCloudSpider):
    name = "tokyo_higashi_shinkin_bank_jp"
    item_attributes = {
        "brand": "東京東信用金庫",
        "brand_wikidata": "Q11524925",
        "extras": {"brand:en": "Tokyo Higashi Shinkin Bank"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/higashin/api/proxy2/shop/list"
    additional_args = "&category=01.02.03.04"
    website_formatter = "https://pkg.navitime.co.jp/higashin/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            return

        if phone := source_feature.get("phone"):
            if phone != "－":
                item["phone"] = phone

        match source_feature["categories"][0]["code"]:
            case "01":
                apply_category(Categories.BANK, item)
                item["extras"]["atm"] = "yes"
            case "02":
                apply_category(Categories.BANK, item)
            case "03":
                apply_category(Categories.ATM, item)
            case "04":
                apply_category(Categories.OFFICE_FINANCIAL, item)
            case _:
                return

        item["branch"] = source_feature.get("name", "")
        if ruby := source_feature.get("ruby"):
            item["extras"]["branch:ja-Hira"] = ruby

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        counter_hours = OpeningHours()
        atm_hours = OpeningHours()
        for column in detail["detailColumns"]:
            for text in column["columns"].get("text", []):
                # e.g. "窓口営業時間（平日）": "9:00～11:30 / 12:30～15:00", "ATM営業時間（日曜日）": "非稼動"
                if not (m := re.fullmatch(r"(窓口|ATM)営業時間（(.+)）", text["label"])):
                    continue
                days = {"平日": DAYS_WEEKDAY, "土曜日": ["Sa"], "日曜日": ["Su"]}.get(m.group(2))
                if days is None:
                    continue
                oh = counter_hours if m.group(1) == "窓口" else atm_hours
                if text["value"] == "非稼動":
                    oh.set_closed(days)
                for start_time, end_time in re.findall(r"(\d+:\d+)\s*[～~]\s*(\d+:\d+)", text["value"]):
                    oh.add_days_range(days, start_time, end_time)

        if source_feature["categories"][0]["code"] == "03":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
