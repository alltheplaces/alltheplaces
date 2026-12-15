import re
from typing import Iterable

from pyproj import Transformer
from scrapy.http import Response

from locations.categories import Categories, Extras, PaymentMethods, apply_category, apply_yes_no, map_payment
from locations.hours import DAYS_JP, OpeningHours, day_range, sanitise_day
from locations.items import Feature
from locations.storefinders.mapion import MapionSpider

# Tokyo (EPSG:4301) -> WGS 84 (EPSG:4326) via EPSG:15484 (Tokyo to WGS 84 (108)).
TOKYO_TO_WGS84 = Transformer.from_pipeline("EPSG:15484")

PAYMENTS = {
    "Master": PaymentMethods.MASTER_CARD,
    "WeChat Pay": PaymentMethods.WECHAT,
    "銀行Pay": PaymentMethods.BANK_PAY,
    "銀聯": PaymentMethods.UNIONPAY,
    "交通系": PaymentMethods.ICSF,
    "楽天edy": PaymentMethods.EDY,
    "d払い": PaymentMethods.D_BARAI,
    "楽天ペイ": PaymentMethods.RAKUTEN_PAY,
    "メルペイ": PaymentMethods.MERPAY,
}
# Holiday-only day names; hours on public holidays aren't mapped
HOLIDAYS = {"祝", "祝前日", "連休最終日"}


class GyozaNoOhshoJPSpider(MapionSpider):
    name = "gyoza_no_ohsho_jp"
    item_attributes = {"brand": "餃子の王将", "brand_wikidata": "Q11666805"}
    api_group = "ohsho2"
    website_template = "https://map.ohsho.co.jp/b/ohsho/info/{}/"

    def post_process_item(self, item: Feature, data: dict, response: Response) -> Iterable[Feature]:
        # e.g. "2026年12月18日グランドオープン／11:00～22:30", not open yet
        if "グランドオープン／" in data["opening_hours"]:
            return
        # This group ignores dtm=wgs: the store pages give these values as latitudeTky/longitudeTky
        item["lat"], item["lon"] = TOKYO_TO_WGS84.transform(float(data["latitude"]), float(data["longitude"]))
        item["branch"] = item.pop("name").removesuffix("店")
        if data["shop_type"] == "2":
            # A newer format with its own name, so NSI's name:ja would be wrong
            item["name"] = item["extras"]["name:en"] = "GYOZA OHSHO"
            item["extras"]["name:ja"] = ""
        item["extras"]["branch:ja-Hira"] = data["poi_name_yomi"].removesuffix("てん")
        item["image"] = data.get("shop_img_url1")
        item["opening_hours"] = self.parse_hours(data["opening_hours"])

        if seats := re.match(r"(\d+)席", data.get("seats", "")):
            item["extras"]["capacity"] = seats.group(1)
        apply_yes_no(
            Extras.DELIVERY, item, data.get("delivery_uber_flg") == "1" or data.get("delivery_demaekan_flg") == "1"
        )
        apply_yes_no(Extras.TAKEAWAY, item, data.get("takeout_epark_flg") == "1")
        if data.get("non_smoking_flg") == "1":
            apply_yes_no(Extras.SMOKING, item, False, False)
        apply_yes_no(Extras.PARKING, item, data.get("parking_flg") == "1")
        if data["barrier_free_info"] == "未対応":  # "not accessible"
            apply_yes_no(Extras.WHEELCHAIR, item, False, False)
        elif "スロープ" in data["barrier_free_info"]:  # step-free ramp at the entrance
            apply_yes_no(Extras.WHEELCHAIR, item, True)
        apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, "バリアフリーに対応したトイレ" in data["barrier_free_info"])

        # e.g. "交通系（Suica、ICOCAなど）※PiTaPa不可、楽天edy、iD"
        payments = "、".join(data.get(key, "") for key in ("credit_info", "electronic_info", "cord_payment_info"))
        for method in re.sub(r"（.*?）|※\S*?(?=、|$)", "", payments).split("、"):
            if method in PAYMENTS:
                apply_yes_no(PAYMENTS[method], item, True)
            else:
                map_payment(item, method.upper(), PaymentMethods)

        apply_category(Categories.RESTAURANT, item)
        yield item

    def parse_hours(self, text: str) -> OpeningHours | None:
        # e.g. "月～土／11:15～22:00（ラストオーダー21:30）<br>日／11:15～21:30（ラストオーダー21:00）<br>定休日／火曜日"
        oh = OpeningHours()
        lines = re.split(r"<br>", re.sub(r"[（(].*?[）)]|深夜|翌", "", text), flags=re.IGNORECASE)
        for i, line in enumerate(lines):
            if not line.strip() or "場合" in line:
                # Holiday exceptions and notices of changed hours follow
                break
            days_text, separator, times = line.rpartition("／")
            # Notes start with "※" and can run over several lines; only the first line has hours without days
            if line.startswith("※") or not (separator or i == 0):
                continue
            if days_text == "定休日":
                for day in times.split("、"):
                    if not (day := sanitise_day(day, DAYS_JP)):
                        return None
                    oh.set_closed(day)
                continue
            days = []
            for token in re.split(r"[、・]", days_text or "月～日"):
                if token in HOLIDAYS:
                    continue
                start, _, end = token.partition("～")
                if not (start := sanitise_day(start, DAYS_JP)) or not (end := sanitise_day(end or token, DAYS_JP)):
                    # "第1月曜日" (first Monday of the month) and opening notices can't be mapped
                    return None
                days += day_range(start, end)
            for open_time, close_time in re.findall(r"(\d{1,2}:\d\d)～(\d{1,2}:\d\d)", times):
                hour, minute = close_time.split(":")
                oh.add_days_range(days, open_time, f"{int(hour) % 24:02}:{minute}" if hour != "24" else close_time)
        return oh
