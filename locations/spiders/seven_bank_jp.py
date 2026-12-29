import re
from typing import Iterable

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_JP, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.location_cloud import LocationCloudSpider


class SevenBankJPSpider(LocationCloudSpider):
    name = "seven_bank_jp"
    item_attributes = {"brand": "セブン銀行", "brand_wikidata": "Q7457182", "name": "セブン銀行"}
    custom_settings = {"DOWNLOAD_TIMEOUT": 60}
    api_endpoint = "https://location.sevenbank.co.jp/sevenbank/api/proxy2/shop/list"
    additional_args = "&add=detail"
    website_formatter = "https://location.sevenbank.co.jp/sevenbank/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = source_feature["name"].removesuffix("　共同出張所")
        item["extras"]["branch:ja-Hira"] = source_feature["ruby"]
        apply_category(Categories.ATM, item)

        details = (source_feature.get("details") or [{}])[0]
        texts = {text["label"]: text["value"] for text in details.get("texts", [])}
        if hours := texts.get("営業時間"):
            item["opening_hours"] = self.parse_hours(hours)

        yield item

    @staticmethod
    def parse_hours(value: str) -> OpeningHours | None:
        # e.g. "24時間営業<br>※利用時間が異なる場合があります", "9:00-23:00<br>※...",
        # "平日 8:00-21:00 土日祝 9:00-21:00<br>※...", "10:00-21:00 火日 9:00-21:00",
        # "平日土 24時間営業 日曜 8:00-24:00", "24時間営業ではありません"
        hours = value.split("<br>")[0].strip()
        segments = re.findall(r"\s*([^\d\s]*)\s*(24時間営業|24H営業|24時間|\d{1,2}:\d{2}-\d{1,2}:\d{2})", hours)
        parsed_text = "".join(label + times for label, times in segments)
        if not segments or parsed_text != re.sub(r"\s", "", hours):
            # Unknown format, e.g. "(1)10:00-21:00 (2)10:00-22:00" for several ATMs
            return None

        times_by_day = {}
        for label, times in segments:
            if times.startswith("24"):
                times = "00:00-23:59"
            if not label:
                days = [day for day in DAYS if day not in times_by_day]
            else:
                days = []
                if "平日" in label:
                    days += DAYS_WEEKDAY
                day_chars = re.sub(r"平日|祝|曜", "", label)
                if re.sub(r"[月火水木金土日]", "", day_chars):
                    return None
                days += [DAYS_JP[day] for day in day_chars]
            for day in days:
                times_by_day[day] = times.split("-")

        oh = OpeningHours()
        for day, (start_time, end_time) in times_by_day.items():
            oh.add_range(day, start_time, end_time)
        return oh
