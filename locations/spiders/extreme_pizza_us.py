import re
from html import unescape
from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class ExtremePizzaUSSpider(Spider):
    name = "extreme_pizza_us"
    item_attributes = {"brand": "Extreme Pizza", "brand_wikidata": "Q5422364"}
    allowed_domains = ["www.extremepizza.com"]
    start_urls = ["https://www.extremepizza.com/store-locator/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        config = chompjs.parse_js_object(response.text.split("storeLocatorConfig(", 1)[1])

        for location in config["locations"]:
            if "no longer open" in (location.get("description") or "").lower():
                continue  # Permanently closed store still listed in the locator config

            item = DictParser.parse(location)
            item["ref"] = location["id"]
            # "Berkeley - Shattuck Avenue, California"
            item["branch"] = re.sub(r",\s*[^,]+$", "", item.pop("name")).strip()
            item["street_address"] = item.pop("street")
            item["phone"] = location.get("phone_number")
            item["website"] = response.urljoin(location["url"])
            if location.get("google_place_id"):
                item["extras"]["ref:google:place_id"] = location["google_place_id"]

            item["opening_hours"] = self.parse_opening_hours(location.get("hours") or "")

            apply_category(Categories.FAST_FOOD, item)
            item["extras"]["cuisine"] = "pizza"

            yield item

    @staticmethod
    def parse_opening_hours(hours: str) -> OpeningHours | None:
        """The hours are HTML lines such as "Monday 11am - 8pm" or "Closed Mondays"."""
        oh = OpeningHours()
        text = re.sub(r"<br\s*/?>|</p>", "\n", hours)
        text = unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")

        for line in text.splitlines():
            line = line.strip()
            if closed := re.match(r"Closed\s+([A-Za-z]+)", line):
                if day := sanitise_day(closed.group(1)):
                    oh.set_closed(day)
                continue
            if not (
                rule := re.search(
                    r"([A-Za-z]+)\s+(\d{1,2}(?::\d{2})?\s*[ap]m)\s*[-–]\s*(\d{1,2}(?::\d{2})?\s*[ap]m)",
                    line,
                    re.I,
                )
            ):
                continue
            if day := sanitise_day(rule.group(1)):
                oh.add_range(
                    day,
                    rule.group(2),
                    rule.group(3),
                    time_format=["%I:%M%p", "%I:%M %p", "%I%p", "%I %p"],
                )

        return oh if oh else None
