import re
from typing import Any, Iterable

from pyproj import Transformer
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_JP, OpeningHours
from locations.items import Feature

TOKYO_TO_WGS84 = Transformer.from_pipeline("EPSG:15484")
MAPFAN_RE = re.compile(r"MAP=E(\d+)\.(\d+)\.(\d+)\.(\d+)N(\d+)\.(\d+)\.(\d+)\.(\d+)")
TIME_RE = re.compile(r"(\d{1,2}:\d{2})[~〜～](\d{1,2}:\d{2})")
# The source's default point, used when a venue has no real location
MAPFAN_DEFAULT = "MAP=E138.00.11.2N36.59.49.0"
# Dates and holidays, whose 月/日 characters are not weekdays
DATE = r"(?:翌年?)?(?:\d+月|\d+/)\d+日?"
NOT_WEEKDAYS_RE = re.compile(rf"{DATE}(?:\s*(?:[〜～~\-]|から)\s*(?:{DATE}|\d+日?))?(?:まで)?|年末年始|祝日|元[日旦]")


def dms_to_deg(deg: str, minutes: str, sec: str, frac: str) -> float:
    return int(deg) + int(minutes) / 60 + float(f"{sec}.{frac}") / 3600


class FreespotJPSpider(Spider):
    name = "freespot_jp"
    allowed_domains = ["www.freespot.com"]
    item_attributes = {
        "extras": {
            "internet_access": "wlan",
            "internet_access:operator": "FREESPOT",
            "internet_access:operator:wikidata": "Q11199744",
        },
    }
    start_urls = ["https://www.freespot.com/map/list.php?ds=01&pi=50&page=1"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Any]:
        rows = response.xpath("//tr[td[@id='shop'] and td[@id='info']]")
        for row in rows:
            ref = row.xpath(".//td[@id='shop']/a/@href").re_first(r"n=(\d+)")
            if not ref:
                continue
            item = Feature()
            item["ref"] = ref
            item["name"] = row.xpath(".//td[@id='shop']/a/text()").get()
            item["website"] = response.urljoin(row.xpath(".//td[@id='shop']/a/@href").get())

            info_text = row.xpath("string(.//td[@id='info'])").get("")
            addr = info_text.split("TEL.", 1)[0].strip()
            if addr.startswith("〒"):
                item["postcode"] = addr[1:9]
                addr = addr[9:].strip()
            item["addr_full"] = addr

            item["phone"] = row.xpath(".//td[@id='info']/text()").re_first(r"TEL\.([^\s]+)")
            if item["phone"] in ["", "-", "--"]:
                item["phone"] = None

            icons = row.xpath(".//td[@id='shop']//img/@src").getall()
            if any("icon_21.gif" in i for i in icons):
                item["extras"]["internet_access:fee"] = "no"
            elif any("icon_22.gif" in i for i in icons):
                item["extras"]["internet_access:fee"] = "yes"
            if any("icon_31.gif" in i for i in icons):
                item["extras"]["socket:nema_1_15"] = "yes"

            mapfan = row.xpath(".//a[contains(@href, 'mapfan.com')]/@href").get("")
            if MAPFAN_DEFAULT not in mapfan and (m := MAPFAN_RE.search(mapfan)):
                lon = dms_to_deg(*m.group(1, 2, 3, 4))
                lat = dms_to_deg(*m.group(5, 6, 7, 8))
                item["lat"], item["lon"] = TOKYO_TO_WGS84.transform(lat, lon)

            hours_text = row.xpath(".//td[@id='info']/text()[contains(., '休日')]").get()
            if hours_text:
                item["opening_hours"] = self.parse_hours(hours_text)

            apply_category(Categories.ANTENNA, item)
            yield item

        next_page = response.xpath("//a[contains(text(), '次を表示')]/@href").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)
        elif len(rows) < 50:
            current_ds = int(response.url.split("ds=")[1].split("&")[0])
            if current_ds < 47:
                next_ds = f"{current_ds + 1:02d}"
                yield response.follow(f"/map/list.php?ds={next_ds}&pi=50&page=1", callback=self.parse)

    def parse_hours(self, text: str) -> OpeningHours | None:
        text = text.replace("\u3000", " ").strip()
        if "24時間" in text:
            oh = OpeningHours()
            oh.add_days_range(DAYS, "00:00", "23:59")
            return oh

        times = TIME_RE.findall(text)
        if len(times) != 1:
            return None

        closed_match = re.search(r"休日[:：]\s*(.*)", text)
        closed_text = closed_match.group(1) if closed_match else ""
        open_part = text[: closed_match.start()] if closed_match else text
        if any(k in closed_text for k in ["無休", "なし"]):
            if re.search(r"[月火水木金土日祝]", open_part.replace(times[0][0], "", 1).replace(times[0][1], "", 1)):
                return None
            oh = OpeningHours()
            oh.add_days_range(DAYS, times[0][0], times[0][1])
            return oh

        closed_days = set()
        for token in filter(None, re.split(r"[、,，・（）()\s]+", NOT_WEEKDAYS_RE.sub("", closed_text))):
            if day := re.fullmatch(r"(?:毎週)?([月火水木金土日])(?:曜日?)?", token):
                closed_days.add(DAYS_JP[day.group(1)])
            else:
                return None
        if not closed_days:
            return None
        oh = OpeningHours()
        for day in DAYS:
            if day in closed_days:
                oh.set_closed(day)
            else:
                oh.add_range(day, times[0][0], times[0][1])
        return oh
