import html
import re
import unicodedata
from collections.abc import Iterable
from typing import Any, ClassVar

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT

BANKS = {
    "RB": {"brand": "りそな銀行", "brand_en": "Resona Bank", "wikidata": "Q11281447"},
    "SR": {"brand": "埼玉りそな銀行", "brand_en": "Saitama Resona Bank", "wikidata": "Q4671591"},
    "KM": {"brand": "関西みらい銀行", "brand_en": "Kansai Mirai Bank", "wikidata": "Q62679053"},
    "MB": {"brand": "みなと銀行", "brand_en": "Minato Bank", "wikidata": "Q11279163"},
}

DAY_CHARS = "平日全月火水木金土日祝曜祭・･"
RANGE_CHARS = "～~〜-－−—–"
DAY_NAMES = {"月": "Mo", "火": "Tu", "水": "We", "木": "Th", "金": "Fr", "土": "Sa", "日": "Su"}
DAY_ORDER = "月火水木金土日"
TIME_RANGE_RE = re.compile(r"(\d{1,2}:\d{2})\s*[～~〜\-－−—–]\s*(\d{1,2}:\d{2})")


class ResonaBankJPSpider(Spider):
    name = "resona_bank_jp"
    allowed_domains: ClassVar[list[str]] = ["www.resonabank.co.jp"]
    start_urls: ClassVar[list[str]] = [
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_rb.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_sr.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_km.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_mb.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_rb_atm5.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_sr_atm5.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_km_atm5.json",
        "https://www.resonabank.co.jp/kojin/tenpo_atm/json/store_seminar_mb_atm5.json",
    ]
    # Akamai returns 403 unless the request looks like a browser fetch.
    custom_settings: ClassVar[dict] = {
        "DEFAULT_REQUEST_HEADERS": {
            "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://www.resonabank.co.jp/kojin/tenpo_atm/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": BROWSER_DEFAULT,
        },
    }

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for store in response.json():
            store_type = store["storeType"]
            # View Altte ATMs (storeType 8) are run by another operator.
            if store_type == 8:
                continue

            bank = BANKS[store["type"]]
            item = Feature()
            item["ref"] = store["sid"]
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
            item["name"] = bank["brand"]
            item["brand"] = bank["brand"]
            item["brand_wikidata"] = bank["wikidata"]
            item["extras"]["brand:ja"] = bank["brand"]
            item["extras"]["brand:en"] = bank["brand_en"]
            item["website"] = (
                "https://www.resonabank.co.jp/kojin/tenpo_atm/store/"
                f"?sid={store['sid']}&type={store['type']}&storeType={store_type}"
            )
            item["postcode"] = store["postalCode"]
            item["extras"]["addr:province"] = store["addressA"]
            item["city"] = store["addressB"]
            item["street_address"] = store["addressC"]
            item["branch"] = self.clean_branch(store, bank["brand"])
            if name_hira := store.get("nameHira"):
                item["extras"]["branch:ja-Hira"] = name_hira.strip()
            if phone := self.get_phone(store):
                item["phone"] = phone

            hours = store.get("businessHours") or {}
            if store_type == 5:
                apply_category(Categories.ATM, item)
                if atm_hours := self.parse_hours(hours.get("atmBusinessHours", "")):
                    item["opening_hours"] = atm_hours
            else:
                if store_type == 2:
                    apply_category(Categories.BANK, item)
                else:
                    # Corporate offices, Seven Days Plazas and loan plazas.
                    apply_category(Categories.OFFICE_FINANCIAL, item)
                if desk_hours := self.parse_hours(hours.get("content", "")):
                    item["opening_hours"] = desk_hours
                if atm_hours := self.parse_hours(hours.get("atmBusinessHours", "")):
                    apply_yes_no(Extras.ATM, item, True)
                    item["extras"]["opening_hours:atm"] = atm_hours.as_opening_hours()

            yield item

    @staticmethod
    def clean_branch(store: dict, brand: str) -> str:
        name = re.sub(r"^【[^】]*】[\s　]*", "", store["name"].strip())
        name = name.removeprefix(brand).strip(" 　")
        if store["storeType"] == 5:
            name = re.sub(r"[\s　]*無人(?:ATM|ＡＴＭ)$", "", name).strip(" 　")
            name = name.removesuffix("出張所").strip(" 　")
        return name

    @staticmethod
    def get_phone(store: dict) -> str | None:
        tel = store.get("telBtnData") or {}
        if tel.get("flag") != 1:
            return None
        for detail in tel.get("detail", []):
            number = detail.get("telNumber")
            if detail.get("telFlag") == 1 and number and number != "0":
                return number
        return None

    @staticmethod
    def normalize_hours_text(value: str) -> str:
        text = html.unescape(value or "")
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = unicodedata.normalize("NFKC", text).replace("\u3000", " ")
        text = re.sub(r"(\d)\s*:\s*(\d)", r"\1:\2", text)
        text = re.sub(r"(?<!\d)(\d):(\d{2})", r"0\1:\2", text)
        text = re.sub(r"翌日\s*(\d{1,2}):(\d{2})", lambda m: f"{int(m.group(1)) + 24}:{m.group(2)}", text)
        return re.sub(r"(?<=\d)\s*[-~〜～－−—–ーｰ]\s*(?=\d)", "～", text)

    @staticmethod
    def parse_days(label: str) -> list[str]:
        label = unicodedata.normalize("NFKC", label)
        label = label.replace("曜日", "").replace("曜", "")
        label = label.replace("祝祭日", "祝").replace("祝日", "祝").replace("祭日", "祭")
        days: list[str] = []
        for part in re.split(r"[/・･、,]", label):
            # Public holidays (祝) are skipped: OpeningHours cannot express them.
            part = part.replace("祝", "").replace("祭", "").strip()
            if not part:
                continue
            if "平日" in part:
                for day in ("Mo", "Tu", "We", "Th", "Fr"):
                    if day not in days:
                        days.append(day)
            elif "全日" in part:
                for day in ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"):
                    if day not in days:
                        days.append(day)
            elif match := re.fullmatch(r"([月火水木金土日])[～~〜\-－−]([月火水木金土日])", part):
                start = DAY_ORDER.index(match.group(1))
                end = DAY_ORDER.index(match.group(2))
                day_range = DAY_ORDER[start : end + 1] if start <= end else DAY_ORDER[start:] + DAY_ORDER[: end + 1]
                for char in day_range:
                    if DAY_NAMES[char] not in days:
                        days.append(DAY_NAMES[char])
            else:
                for char in part:
                    if char in DAY_NAMES and DAY_NAMES[char] not in days:
                        days.append(DAY_NAMES[char])
        return days

    @classmethod
    def parse_hours(cls, value: str) -> OpeningHours:
        oh = OpeningHours()
        pending_days = None
        for raw_line in cls.normalize_hours_text(value).split("\n"):
            line = raw_line.strip()
            if not line or line.startswith(("※", "・", "*", "毎月")):
                continue
            line = line.split("※")[0]
            line = re.sub(r"\([^)\n]*\)", "", line)
            line = re.sub(r"<[^>\n]*>", "", line).replace("·", "・").replace("･", "・")
            if not line.strip():
                continue
            line = re.sub(r"24\s*(?:H|時間)(?:営業)?", "00:00～24:00", line, flags=re.IGNORECASE)
            matches = list(TIME_RANGE_RE.finditer(line))
            if not matches:
                stripped = re.sub(r"[\s/／・･、,]", "", line)
                if (
                    stripped
                    and all(char in DAY_CHARS or char in RANGE_CHARS for char in stripped)
                    and not any(word in line for word in ("休業", "定休", "営業", "時間", "頃"))
                ):
                    pending_days = line
                continue

            current_days = None
            previous_end = 0
            for index, match in enumerate(matches):
                gap = line[previous_end : match.start()]
                if "第" in gap and any(char in "月火水木金土日" for char in gap):
                    # e.g. "第2・第3土曜/9:00～17:00" cannot be expressed in OpeningHours.
                    current_days = []
                    previous_end = match.end()
                    continue
                label = "".join(char for char in gap if char in DAY_CHARS or char in RANGE_CHARS)
                if any(char in "平日全月火水木金土日祝祭" for char in label):
                    current_days = cls.parse_days(label)
                elif current_days is None and pending_days is not None:
                    current_days = cls.parse_days(pending_days)
                if current_days is None:
                    current_days = []
                if current_days:
                    oh.add_days_range(current_days, match.group(1), match.group(2))
                previous_end = match.end()
                if index == 0 and pending_days is not None:
                    pending_days = None
        return oh
