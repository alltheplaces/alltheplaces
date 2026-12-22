from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours, sanitise_day
from locations.items import Feature


class SarkuJapanUSSpider(Spider):
    name = "sarku_japan_us"
    item_attributes = {"brand": "Sarku Japan", "brand_wikidata": "Q7424243"}
    start_urls = ["https://www.sarkujapan.com/core/views/SarkuTheme2026/json/map.json"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.json():
            street, _, city_line = location["address"].partition("<br>")
            city, state, postcode = [part.strip() for part in city_line.split(",")]
            item = DictParser.parse(
                {
                    "ref": location["markerId"],
                    "name": location["title"],
                    "lat": location["dataLat"],
                    "lon": location["dataLng"],
                    "street_address": street,
                    "city": city,
                    "state": state,
                    "postcode": postcode,
                    "website": location["labelLink"],
                }
            )
            item["branch"] = item.pop("name")
            item["opening_hours"] = self.parse_opening_hours(location["workDays"])
            apply_category(Categories.FAST_FOOD, item)
            yield item

    def parse_opening_hours(self, work_days: str) -> OpeningHours:
        oh = OpeningHours()
        for rule in work_days.split("<br>"):
            days, _, times = rule.strip().partition(": ")
            if not days:
                continue
            day_names = [sanitise_day(day) for day in days.split("-")]
            if len(day_names) == 2:
                day_range = DAYS[DAYS.index(day_names[0]) : DAYS.index(day_names[1]) + 1]
            else:
                day_range = day_names
            if times == "Closed":
                for day in day_range:
                    oh.set_closed(day)
            else:
                start_time, end_time = [time.strip() for time in times.replace(" to ", "-").split("-")]
                for day in day_range:
                    oh.add_range(day, start_time, end_time, time_format=["%I:%M%p", "%I%p"])
        return oh
