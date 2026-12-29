import json
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.location_cloud import LocationCloudSpider

FLAGS = {
    "ベビーベッドあり": "infant_bed=yes",
    "授乳スペースあり": "baby_feeding=room",
    "キッズコーナーあり": Extras.KIDS_AREA,
}

HOURS_DAYS = {
    "open_monday": "Mo",
    "open_tuesday": "Tu",
    "open_wednesday": "We",
    "open_thursday": "Th",
    "open_friday": "Fr",
    "open_saturday": "Sa",
    "open_sunday": "Su",
}


class HokenNoMadoguchiJPSpider(LocationCloudSpider):
    name = "hoken_no_madoguchi_jp"
    item_attributes = {"brand": "ほけんの窓口", "brand_wikidata": "Q17218209"}
    api_endpoint = "https://shop.hokennomadoguchi.com/hmg/api/proxy_hmd/shop/list"
    website_formatter = "https://shop.hokennomadoguchi.com/hmg/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = source_feature["name"].removesuffix("店")
        if ruby := source_feature.get("ruby"):
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby)

        apply_category(Categories.OFFICE_INSURANCE, item)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.find("spotDetail = ")
        if start == -1:
            yield item
            return
        detail = json.JSONDecoder().raw_decode(response.text, start + len("spotDetail = "))[0]

        texts = {}
        flags = {flag["label"]: flag["value"] == "true" for flag in detail.get("flags", {}).values()}
        for column in detail.get("detailColumns", []):
            columns = column.get("columns", {})
            for text in columns.get("text", []):
                texts.setdefault(text["label"], text["value"])
            for flag in columns.get("flag", []):
                flags[flag["label"]] = flag["value"] == "true"

        for label, tag in FLAGS.items():
            apply_yes_no(tag, item, flags.get(label, False))

        if phone := texts.get("お問い合わせ") or detail.get("phone"):
            item["phone"] = phone

        oh = OpeningHours()
        business_hours = detail.get("businessHours") or {}
        if isinstance(business_hours, dict):
            for key, day in HOURS_DAYS.items():
                if key not in business_hours:
                    continue
                periods = business_hours[key] or []
                if not periods:
                    oh.set_closed(day)
                for period in periods:
                    if period.get("open") and period.get("close"):
                        oh.add_range(day, period["open"], period["close"])
        if oh.day_hours or oh.days_closed:
            item["opening_hours"] = oh

        yield item
