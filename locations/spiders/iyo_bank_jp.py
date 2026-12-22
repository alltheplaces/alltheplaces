import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_WEEKDAY, DAYS_WEEKEND, OpeningHours
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.canly import CanlySpider

# Readings leave out the office type: "本町支店（ホンマチ）" is ほんまちしてん.
OFFICE_TYPE_READINGS = {"支店": "シテン", "出張所": "シュッチョウジョ"}
ATM_DAYS = {"平日": DAYS_WEEKDAY, "土日祝": DAYS_WEEKEND, "土曜": ["Sa"], "日祝": ["Su"]}
FACILITIES = {
    "駐車場あり": Extras.PARKING,
    "トイレあり": Extras.TOILETS,
    "スロープあり": Extras.WHEELCHAIR,
}


class IyoBankJPSpider(CanlySpider):
    name = "iyo_bank_jp"
    item_attributes = {"brand": "伊予銀行", "brand_wikidata": "Q2895314"}
    api_endpoint = "https://api.site.can-ly.com/v2/directories/5/shops/search"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        # Names end with their reading in katakana: "本町支店（ホンマチ）".
        name = feature["nameKanji"]
        if reading := re.search(r"（([ァ-ヶー・　]+)）$", name):
            item["branch"] = name[: reading.start()]
            kana = reading[1]
            for office_type, office_type_reading in OFFICE_TYPE_READINGS.items():
                if item["branch"].endswith(office_type):
                    kana += office_type_reading
            # SMARTplus names keep a note on the branch they replaced, "（立花支店）", which the reading skips.
            if "（" not in item["branch"]:
                item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(kana)
        else:
            item["branch"] = name
        item["website"] = f"https://map.iyobank.co.jp/detail/{feature['storeCode']}/"
        if feature["brand"]["name"] == "ATM":
            apply_category(Categories.ATM, item)
        else:
            apply_category(Categories.BANK, item)
        yield item

    def post_process_detail(
        self, item: Feature, response: Response, feature: dict, cms_item_values: list
    ) -> Iterable[Feature]:
        atm_hours = OpeningHours()
        for cms_item in cms_item_values:
            content = cms_item["content"]
            match content["title"]:
                case "店舗画像":
                    item["image"] = content["urlTextImage"]["items"][0]["img"]
                case "設備":
                    for entry in content["checkBoxComposite"]["items"]:
                        if tag := FACILITIES.get(entry["text"]):
                            # A shop without a slope may still be step-free, so only "yes" is kept for wheelchair.
                            apply_yes_no(tag, item, entry["checked"], apply_positive_only=tag == Extras.WHEELCHAIR)
                case "ATM営業時間":
                    for line in content["textArea"]["items"][0]["text"].splitlines():
                        days, times = line.split()
                        if times == "－":
                            atm_hours.set_closed(ATM_DAYS[days])
                        else:
                            atm_hours.add_days_range(ATM_DAYS[days], *times.split("～"))

        if feature["brand"]["name"] == "ATM":
            item["opening_hours"] = atm_hours
        elif atm_hours:
            apply_yes_no(Extras.ATM, item, True)
            item["extras"]["opening_hours:atm"] = atm_hours.as_opening_hours()
        yield item
