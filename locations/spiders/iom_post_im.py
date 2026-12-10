import re
from itertools import groupby
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_3_LETTERS, DAYS_EN, day_range
from locations.items import Feature

IOM_POST = {"operator": "Isle of Man Post Office", "operator_wikidata": "Q3432267"}
POSTCODE = re.compile(r"\bIM\d{1,2}\s*\d[A-Z]{2}\b")


def days_of(text: str) -> list[str]:
    # "Mon - Fri", "Monday - Sunday", "Tues - Fri", "Sat", "Sunday"
    names = [DAYS_EN[d.title()] for d in re.findall(rf"\b({'|'.join(DAYS_3_LETTERS)})[a-z]*", text, re.I)]
    if len(names) >= 2 and "-" in text:
        return day_range(names[0], names[1])
    return names


class IomPostIMSpider(Spider):
    name = "iom_post_im"
    allowed_domains = ["www.iompost.com"]
    # The site's "touch points": mostly post boxes, then counters, parcel collection points and lockers.
    FIELDS = ["Name", "TouchPointType", "Location", "AdditionalInformation", "Description"]

    def make_request(self, page: int) -> Request:
        fields = "&".join(f"fields%5B{i}%5D={field}" for i, field in enumerate(self.FIELDS))
        return Request(
            f"https://www.iompost.com/api/customer-touch-points?{fields}&pagination%5Bpage%5D={page}&pagination%5BpageSize%5D=100",
        )

    async def start(self) -> AsyncIterator[Any]:
        yield self.make_request(1)

    def parse(self, response: Response) -> Any:
        for location in response.json()["data"]:
            if item := self.parse_location(location):
                yield item
        pagination = response.json()["meta"]["pagination"]
        if pagination["page"] < pagination["pageCount"]:
            yield self.make_request(pagination["page"] + 1)

    def parse_location(self, location: dict) -> Feature | None:
        kind = location.get("TouchPointType")
        name = (location.get("Name") or "").strip()
        information = location.get("AdditionalInformation") or ""

        item = Feature()
        item["ref"] = str(location["id"])
        if geometry := (location.get("Location") or {}).get("geometry"):
            item["lon"], item["lat"] = geometry["coordinates"]
        if m := POSTCODE.search(f"{location.get('Description') or ''}\n{information}"):
            item["postcode"] = m.group(0)

        if kind in ("Postbox", "Parcel Postbox"):
            apply_category(Categories.POST_BOX, item)
            item.update(IOM_POST)
            # Post boxes are named by where they stand: "BALDRINE MER STATION, BALDRINE".
            item["extras"]["description"] = name.title() if name.isupper() else name
            if collection_times := self.parse_collection_times(information):
                item["extras"]["collection_times"] = collection_times
            apply_yes_no(Extras.PARCEL_MAIL_IN, item, kind == "Parcel Postbox")
        elif kind in ("Isle of Man Post Office Counter", "Head Office"):
            apply_category(Categories.POST_OFFICE, item)
            item.update(IOM_POST)
            item["branch"] = re.sub(r"\s*Post Office$", "", name)
        elif kind == "Isle of Man Post Office Delivery Office":
            apply_category(Categories.POST_DEPOT, item)
            item.update(IOM_POST)
            item["name"] = name
        elif kind == "Parcel Collection Point":
            # A collection counter inside a shop or garage run by someone else.
            apply_category(Categories.GENERIC_POI, item)
            item["name"] = name
            item["extras"]["post_office"] = "post_partner"
            item["extras"]["post_office:brand"] = IOM_POST["operator"]
            item["extras"]["post_office:brand:wikidata"] = IOM_POST["operator_wikidata"]
            apply_yes_no(Extras.PARCEL_PICKUP, item, True)
        elif kind == "Kiosk":
            # Self-service "Scan & Drop" lockers.
            apply_category(Categories.PARCEL_LOCKER, item)
            item.update(IOM_POST)
            item["name"] = name
            apply_yes_no(Extras.PARCEL_MAIL_IN, item, True)
        else:
            self.crawler.stats.inc_value(f"atp/iom_post_im/unknown_type/{kind}")
            return None
        return item

    @staticmethod
    def parse_collection_times(text: str) -> str:
        # "Collection Times:\nMon - Fri: 17:00\nSat: 11:00" -> "Mo-Fr 17:00; Sa 11:00"
        times = {}
        for line in text.splitlines():
            for hour, minute in re.findall(r"\b(\d{1,2})[:.](\d{2})\b", line):
                for day in days_of(line):
                    times.setdefault(day, set()).add(f"{int(hour):02d}:{minute}")
        by_day = {day: ",".join(sorted(v)) for day, v in times.items()}
        out = []
        for time, days in groupby(DAYS, key=by_day.get):
            if time:
                days = list(days)
                out.append(f"{days[0]}-{days[-1]} {time}" if len(days) > 1 else f"{days[0]} {time}")
        return "; ".join(out)
