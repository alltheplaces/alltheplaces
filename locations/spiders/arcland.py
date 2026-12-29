import json
import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_JP, OpeningHours, day_range
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.location_cloud import LocationCloudSpider


class ArclandSpider(LocationCloudSpider):
    name = "arcland"
    skip_auto_cc_domain = True
    api_endpoint = "https://shop.arclandservice.co.jp/ae-shop/api/proxy2/shop/list"
    website_formatter = "https://shop.arclandservice.co.jp/ae-shop/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if "os" in source_feature["code"]:
            return  # skip places with fake locations

        match source_feature["categories"][0]["name"]:
            case "かつや":
                item["brand_wikidata"] = "Q2855257"
                if name := source_feature.get("name"):
                    item["branch"] = name.removeprefix("かつや ")
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby.removeprefix("カツヤ "))
                apply_category(Categories.FAST_FOOD, item)
            case "からやま":
                item["brand_wikidata"] = "Q96145071"
                if name := source_feature.get("name"):
                    item["branch"] = name.removeprefix("からやま ")
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby.removeprefix("カラヤマ "))
                apply_category(Categories.RESTAURANT, item)
            case _:
                item["brand"] = source_feature["categories"][0]["name"]
                item["branch"] = source_feature.get("name")
                if ruby := source_feature.get("ruby"):
                    item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby)
                apply_category(Categories.RESTAURANT, item)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        for column in detail["detailColumns"]:
            for text in column.get("columns", {}).get("text", []):
                if text["label"] == "営業時間":
                    item["opening_hours"] = self.parse_hours(text["value"])

        flags = {flag["label"]: flag["value"] == "true" for flag in detail["flags"].values()}
        for label, extra in [
            ("テイクアウト", Extras.TAKEAWAY),
            ("デリバリー", Extras.DELIVERY),
            ("駐車場あり", Extras.PARKING),
            ("席予約", Extras.RESERVATION),
            ("朝メニュー", Extras.BREAKFAST),
            ("ペット同伴可", Extras.PETS_ALLOWED),
            ("ドライブスルー", Extras.DRIVE_THROUGH),
            ("クレジットカード", PaymentMethods.CREDIT_CARDS),
        ]:
            if label in flags:
                apply_yes_no(extra, item, flags[label])

        yield item

    @staticmethod
    def parse_days(text: str) -> list[str]:
        text = text.replace("祝日", "").replace("祝", "")
        if "平日" in text:
            return DAYS[:5]
        if m := re.search(r"([月火水木金土日])[～~\-]([月火水木金土日])", text):
            return day_range(DAYS_JP[m[1]], DAYS_JP[m[2]])
        return [DAYS_JP[d] for d in re.findall(r"[月火水木金土日]", text)]

    def parse_hours(self, value: str) -> OpeningHours | None:
        value = value.replace("：", ":")
        value = re.sub(r"(\d+)時(\d+)分", r"\1:\2", value)
        value = re.sub(r"(\d+)時(?!間)", r"\1:00", value)
        hours = {}
        closed = []
        for line in re.split(r"<br>|</br>|\n", value):
            if m := re.search(r"([月火水木金土日])曜日は定休日", line):
                closed.append(DAYS_JP[m[1]])
            times = re.findall(r"(\d{1,2}:\d{2})\s*[～~\-]\s*(\d{1,2}:\d{2})", re.sub(r"[（(][^）)]*[）)]?", "", line))
            if not times:
                continue
            prefix = re.split(r"\d", line, maxsplit=1)[0]
            day_text = prefix + "".join(re.findall(r"[（(]([月火水木金土日祝・]+)[）)]", line))
            if day_text.strip(" \u3000[]:／…・"):
                days = self.parse_days(day_text)
                if not days:
                    continue  # e.g. public holidays only
            else:
                days = DAYS
            for day in days:
                hours[day] = times
        if not hours:
            return None
        oh = OpeningHours()
        for day, times in hours.items():
            for open_time, close_time in times:
                oh.add_range(day, open_time, close_time)
        oh.set_closed(closed)
        return oh
