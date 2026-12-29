import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_JP, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

TIME_RANGE_RE = re.compile(r"(AM\d{1,2}:\d{2})[～~](PM\d{1,2}:\d{2})")
VARIANT_RE = re.compile(r"[（(]([月火水木金土日･・祝]+)：(AM\d{1,2}:\d{2})[～~](PM\d{1,2}:\d{2})[）)]")


def parse_opening_hours(text: str) -> OpeningHours | None:
    # Records carrying a dated seasonal note (※…) have no clean recurring
    # weekly pattern, so their hours are omitted.
    if "※" in text:
        return None
    parts = [part.strip() for part in text.split("<br>") if part.strip()]
    if not 1 <= len(parts) <= 2:
        return None
    base = TIME_RANGE_RE.fullmatch(parts[0])
    if not base:
        return None
    oh = OpeningHours()
    if len(parts) == 1:
        oh.add_days_range(DAYS, base.group(1), base.group(2), time_format="%p%I:%M")
        return oh
    variant = VARIANT_RE.fullmatch(parts[1])
    if not variant:
        return None
    # 祝 (public holidays) has no OpeningHours day; it sanitises to None and
    # drops out, leaving the concrete days the variant applies to.
    variant_days = {
        day for token in re.split(r"[･・]", variant.group(1)) if (day := sanitise_day(token, DAYS_JP)) is not None
    }
    if not variant_days:
        return None
    oh.add_days_range(
        [day for day in DAYS if day not in variant_days], base.group(1), base.group(2), time_format="%p%I:%M"
    )
    oh.add_days_range(
        [day for day in DAYS if day in variant_days], variant.group(2), variant.group(3), time_format="%p%I:%M"
    )
    return oh


class YellowHatJPSpider(JSONBlobSpider):
    name = "yellow_hat_jp"
    item_attributes = {"brand": "イエローハット", "brand_wikidata": "Q11285915"}
    start_urls = ["https://www.yellowhat.jp/yellowhat/store/search/get_all_shops"]
    locations_key = "resultBody"
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature["id"] = feature.pop("goutenkodo")
        feature["name"] = feature.pop("tenpomei")
        feature["latitude"] = feature.pop("ido")
        feature["longitude"] = feature.pop("keido")
        feature["phone"] = feature.pop("denwabangou")
        feature["postcode"] = feature.pop("yuubinbangou_7keta_")
        feature["state"] = feature.pop("zyuusyo1_todouhuken_")
        feature["city"] = feature.pop("zyuusyo2_sikutyouson_")
        feature["street-address"] = feature.pop("zyuusyo3_banti_")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["gyoutaikodo"] != 1:  # Only shops; inspection centres, YMS and body-paint stores are excluded
            return
        item["postcode"] = f"{item['postcode'][:3]}-{item['postcode'][3:]}"
        item["website"] = f"https://www.yellowhat.jp/yellowhat/store/store_information?store_code={item['ref']}"
        if oh := parse_opening_hours(feature["eigyouzikan_setumeibun_"]):
            item["opening_hours"] = oh
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item
