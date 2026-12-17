import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours, sanitise_day
from locations.items import Feature

HOURS_RE = re.compile(r"^(.+?) - (.+?) \((.+)\)$")


class MightyTacoUSSpider(Spider):
    name = "mighty_taco_us"
    item_attributes = {"brand": "Mighty Taco", "brand_wikidata": "Q6844210"}
    start_urls = ["https://www.mightytaco.com/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        payload = json.loads(response.xpath('//script[@id="__NUXT_DATA__"]/text()').get())
        groups = self.resolve_nuxt(1, payload)["data"]["site:/api/site/locations"]
        for group in groups:
            for location in group["locations"]:
                item = Feature()
                item["ref"] = location["orderUrl"].rstrip("/").split("/")[-1]
                item["street_address"] = location["street"]
                item["city"] = location["city"]
                item["state"] = location["state"]
                item["postcode"] = location["postalCode"]
                item["phone"] = location["phone"]
                item["lat"] = location["latitude"]
                item["lon"] = location["longitude"]
                item["opening_hours"] = self.parse_hours(location["diningRoomHours"])
                apply_category(Categories.FAST_FOOD, item)
                item["extras"]["cuisine"] = "mexican"
                item["extras"]["takeaway"] = "yes"
                if location["hasDriveThru"]:
                    item["extras"]["drive_through"] = "yes"
                yield item

    def parse_hours(self, hours: list[str]) -> OpeningHours:
        oh = OpeningHours()
        for line in hours:
            if not (match := HOURS_RE.match(line)):
                continue
            opens, closes, days = match.groups()
            if "-" in days:
                start, end = (sanitise_day(day) for day in days.split("-", 1))
                day_range = DAYS[DAYS.index(start) : DAYS.index(end) + 1]
            else:
                day_range = [sanitise_day(days)]
            for day in day_range:
                oh.add_range(day, opens, closes, time_format="%I:%M %p")
        return oh

    def resolve_nuxt(self, idx: int, payload: list, seen: frozenset | None = None) -> Any:
        if seen is None:
            seen = frozenset()
        if not isinstance(idx, int) or idx < 0 or idx >= len(payload) or idx in seen:
            return None
        seen = seen | {idx}
        node = payload[idx]
        if isinstance(node, list):
            if len(node) == 2 and node[0] in ("ShallowReactive", "Reactive", "Ref"):
                return self.resolve_nuxt(node[1], payload, seen)
            return [self.resolve_nuxt(x, payload, seen) if isinstance(x, int) else x for x in node]
        if isinstance(node, dict):
            return {k: self.resolve_nuxt(v, payload, seen) if isinstance(v, int) else v for k, v in node.items()}
        return node
