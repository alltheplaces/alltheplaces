import json
import re
from collections.abc import Iterable
from typing import Any
from urllib.parse import urljoin

from scrapy import Request, Spider
from scrapy.http import Response, TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_FR, OpeningHours, day_range
from locations.items import Feature

DAY_RE = re.compile(
    r"\b(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b"
    r"(?:\s+au\s+(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b)?",
    re.IGNORECASE,
)
TIME_RANGE_RE = re.compile(r"(\d{1,2}h\d{2})\s*-\s*(\d{1,2}h\d{2})")
ADDRESS_RE = re.compile(r"^(?P<street>.+?)\s+[–-]\s+(?P<postcode>\d{5})\s+(?P<city>.+)$")


class OnehundredtwentythreePareBriseFRSpider(Spider):
    name = "123_pare_brise_fr"
    item_attributes = {"brand": "123 Pare-Brise", "brand_wikidata": "Q120734061", "name": "123 Pare-Brise"}
    allowed_domains = ["123parebrise.fr"]
    start_urls = ["https://www.123parebrise.fr/wp-json/123parebrise/v1/points-of-sale"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        stores_by_url: dict[str, list[dict[str, Any]]] = {}
        for store in json.loads(response.text)["features"]:
            store_url = urljoin(response.url, store["properties"]["company_url"])
            stores_by_url.setdefault(store_url, []).append(store)
        for store_url, stores in stores_by_url.items():
            yield Request(store_url, callback=self.parse_store, cb_kwargs={"stores": stores})

    def parse_store(self, response: TextResponse, stores: list[dict[str, Any]]) -> Iterable[Feature]:
        opening_hours, page_street_address = self.parse_store_page(response)
        for store in stores:
            properties = store["properties"]
            item = Feature()
            item["ref"] = properties["id"]
            item["branch"] = properties["name"]
            lon, lat = store["geometry"]["coordinates"]
            item["lat"] = lat
            item["lon"] = lon
            item["street_address"] = properties["street_address"] or page_street_address
            item["city"] = properties["locality"]
            item["postcode"] = properties["postal_code"]
            if state := properties["administrative_area_level_1"]:
                item["state"] = state
            if phone := properties["phone"]:
                item["phone"] = phone
            if email := properties["email"]:
                item["email"] = email
            item["website"] = response.url
            item["opening_hours"] = opening_hours

            apply_category(Categories.SHOP_CAR_REPAIR, item)
            apply_yes_no(Extras.VEHICLE_WINDSCREEN_REPLACEMENT_SERVICES, item, True)
            yield item

    @staticmethod
    def parse_store_page(response: TextResponse) -> tuple[OpeningHours, str | None]:
        opening_hours = OpeningHours()
        street_address = None
        lines = response.xpath(
            '//div[contains(@class, "wpb_text_column")][contains(., "Horaires d")]//p//text()'
        ).getall()
        in_hours = False
        for node in lines:
            for raw_line in node.splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                if "Horaires d" in line:
                    in_hours = True
                    continue
                if not in_hours:
                    if match := ADDRESS_RE.match(line):
                        street_address = match.group("street").strip()
                    continue
                if not (day_match := DAY_RE.search(line)):
                    continue
                start_day = DAYS_FR[day_match.group(1).capitalize()]
                end_day = DAYS_FR[(day_match.group(2) or day_match.group(1)).capitalize()]
                days = day_range(start_day, end_day)
                if "ferm" in line.lower():
                    for day in days:
                        opening_hours.set_closed(day)
                    continue
                for open_time, close_time in TIME_RANGE_RE.findall(line):
                    for day in days:
                        opening_hours.add_range(day, open_time, close_time, time_format="%Hh%M")
        return opening_hours, street_address
