import json
import re
from typing import Iterable

from scrapy.http import Response
from w3lib.html import remove_tags

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.lang_utils import katakana_to_hiragana
from locations.storefinders.location_cloud import LocationCloudSpider

MANAGING_COUNTRIES = {
    "【管理国】中国": "CN",
    "【管理国】台湾": "TW",
    "【管理国】香港": "HK",
    "【管理国】シンガポール": "SG",
    "【管理国】ベトナム": "VN",
    "【管理国】マレーシア": "MY",
    "【管理国】オーストラリア": "AU",
}
FLAGS = {
    "テイクアウト": Extras.TAKEAWAY,
    "駐車場": Extras.PARKING,
    "クレジット(VISA等)": PaymentMethods.CREDIT_CARDS,
}
# Prefectures in JIS X 0401 order, so prefectureCode is the index plus one.
PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県",
]  # fmt: skip


class SaizeriyaSpider(LocationCloudSpider):
    name = "saizeriya"

    item_attributes = {"brand_wikidata": "Q886564"}
    skip_auto_cc_domain = True
    api_endpoint = "https://shop.saizeriya.co.jp/sz_restaurant/api/proxy2/shop/list"
    website_formatter = "https://shop.saizeriya.co.jp/sz_restaurant/spot/detail?code={}"

    def post_process_feature(self, item: Feature, source_feature: dict, **kwargs) -> Iterable[Feature]:

        item["branch"] = (
            source_feature["name"].removeprefix("サイゼリヤ ").removeprefix("Saizeriya　 ").removeprefix("Saizeriya ")
        )
        if ruby := source_feature.get("ruby"):
            item["extras"]["branch:ja-Hira"] = katakana_to_hiragana(ruby.removeprefix("サイゼリヤ"))

        apply_category(Categories.RESTAURANT, item)

        yield item

    def parse_detail_page(self, response: Response, item: Feature, source_feature: dict) -> Iterable[Feature]:
        start = response.text.index("spotDetail = ") + len("spotDetail = ")
        detail = json.JSONDecoder().raw_decode(response.text, start)[0]

        # Overseas stores without a real location sit on the head office in Yoshikawa, Saitama
        if (item["lat"], item["lon"]) == (35.927903, 139.842093):
            item["lat"] = item["lon"] = None
            for flag in detail["flags"].values():
                for label, country in MANAGING_COUNTRIES.items():
                    if flag["value"] == "true" and flag["label"].startswith(label):
                        item["country"] = country

        texts = {}
        for column in detail["detailColumns"]:
            for text in column["columns"].get("text", []):
                texts[text["label"]] = text["value"]
            for flag in column["columns"].get("flag", []):
                if attribute := FLAGS.get(flag["label"]):
                    apply_yes_no(attribute, item, flag["value"] == "true", False)

        if phone := texts.get("電話番号"):
            item["phone"] = remove_tags(phone)

        # 24 hour times, so "10:00～2:00" closes at 2 AM
        hours = texts.get("営業時間", "").split("※")[0].strip()
        if match := re.fullmatch(r"(\d{1,2}:\d{2})[～-](\d{1,2}:\d{2})", hours):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, *match.groups())

        if match := re.match(r"北海道|東京都|京都府|大阪府|.{2,3}県", item["addr_full"]):
            item["extras"]["addr:province"] = match.group(0)
            item["country"] = "JP"
        elif item.get("lat") is not None and 24 <= item["lat"] <= 46 and 122.5 <= item["lon"] <= 154:
            # Overseas rows reuse Japanese prefectureCode values
            item["extras"]["addr:province"] = PREFECTURES[int(detail["prefectureCode"]) - 1]
            item["country"] = "JP"

        yield item
