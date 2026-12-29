import json
import re
from html import unescape
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.location_cloud import LocationCloudSpider


class KyotoShinkinBankJPSpider(LocationCloudSpider):
    name = "kyoto_shinkin_bank_jp"
    item_attributes = {
        "brand": "京都信用金庫",
        "brand_wikidata": "Q11374859",
        "extras": {"brand:en": "Kyoto Shinkin Bank"},
    }
    api_endpoint = "https://map.kyoto-shinkin.co.jp/kyoto-shinkin/api/proxy2/shop/list"
    additional_args = "&category=01.02.03"
    website_formatter = "https://map.kyoto-shinkin.co.jp/kyoto-shinkin/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        if not source_feature.get("categories"):
            return

        match source_feature["categories"][0]["code"]:
            case "01":
                apply_category(Categories.BANK, item)
                item["extras"]["atm"] = "yes"
            case "02":
                apply_category(Categories.ATM, item)
            case "03":
                apply_category(Categories.BANK, item)
            case _:
                return

        if phone := source_feature.get("phone"):
            item["phone"] = phone

        # Strip HTML tags (e.g. <br>) from address
        if item.get("addr_full"):
            item["addr_full"] = re.sub(r"<[^>]+>", " ", unescape(item["addr_full"])).strip()

        item["branch"] = source_feature.get("name", "")
        if ruby := source_feature.get("ruby"):
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        counter_hours = OpeningHours()
        atm_hours = OpeningHours()
        for column in detail["detailColumns"]:
            for text in column["columns"].get("text", []):
                if text["label"] == "店舗営業時間":
                    oh = counter_hours
                elif text["label"] == "ATM営業時間":
                    oh = atm_hours
                else:
                    continue
                if not re.search(r"\d+:\d+", text["value"]):
                    continue  # e.g. a branch without an ATM: "平　日　-<br>土　曜　-<br>…"
                # e.g. "平　日　9:00～11:30/12:30～15:00<br>土　曜　-<br>日　曜　-<br>祝休日　-<br>※…"
                for line in re.split(r"<br\s*/?>", text["value"]):
                    line = line.replace("　", "").replace(" ", "")
                    days = {"平日": DAYS_WEEKDAY, "土曜": ["Sa"], "日曜": ["Su"]}.get(line[:2])
                    if days is None:
                        continue
                    if line[2:] == "-":
                        oh.set_closed(days)
                    for start_time, end_time in re.findall(r"(\d+:\d+)～(\d+:\d+)", line):
                        oh.add_days_range(days, start_time, end_time)

        if source_feature["categories"][0]["code"] == "02":
            item["opening_hours"] = atm_hours
        else:
            item["opening_hours"] = counter_hours
            if atm := atm_hours.as_opening_hours():
                item["extras"]["opening_hours:atm"] = atm

        yield item
