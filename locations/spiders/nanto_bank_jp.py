import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_JP, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider
from locations.user_agents import BROWSER_DEFAULT


class NantoBankJPSpider(LocationCloudSpider):
    name = "nanto_bank_jp"
    item_attributes = {
        "brand": "南都銀行",
        "brand_wikidata": "Q4045062",
        "extras": {"brand:en": "Nanto Bank", "brand:ja": "南都銀行"},
    }
    api_endpoint = "https://pkg.navitime.co.jp/nantobank/api/proxy2/shop/list"
    additional_args = "&category=01.02.03"
    website_formatter = "https://pkg.navitime.co.jp/nantobank/spot/detail?code={}"
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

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
                apply_category(Categories.BANK, item)
                item["extras"]["atm"] = "no"
            case "03":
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
                if text["label"] == "営業時間（窓口）":
                    self.parse_hours(counter_hours, text["value"])
                elif text["label"] == "営業時間（ATM）":
                    self.parse_hours(atm_hours, text["value"])

        if source_feature["categories"][0]["code"] == "03":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item

    @staticmethod
    def parse_hours(oh: OpeningHours, value: str) -> None:
        # e.g. "平日：　9:00～11:30　12:30～15:00<br />土日祝：　―", "平日（月・水・金）：　―", "月～木：　10:00～19:00"
        for line in re.split(r"<br ?/?>", re.sub(r"\s", "", value).replace("：", ":")):
            label, _, times = line.partition(":")
            label = re.sub(r"平日（(.+)）", r"\1", label).replace("平日", "月火水木金").replace("月～木", "月火水木")
            days = [DAYS_JP[char] for char in label if char in DAYS_JP]
            if times in ("―", "－"):
                oh.set_closed(days)
            for start_time, end_time in re.findall(r"(\d{1,2}:\d{2})～(\d{1,2}:\d{2})", times):
                oh.add_days_range(days, start_time, end_time)
