from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_WEEKDAY, OpeningHours


class Lager157Spider(Spider):
    name = "lager_157"
    item_attributes = {"brand": "Lager 157", "brand_wikidata": "Q10553200"}
    start_urls = [
        "https://www.lager157.com/api/store?countryCode=SE",
        "https://www.lager157.com/api/store?countryCode=FI",
        "https://www.lager157.com/api/store?countryCode=DK",
        "https://www.lager157.com/api/store?countryCode=NO",
        "https://www.lager157.com/api/store?countryCode=DE",
        "https://www.lager157.com/api/store?countryCode=NL",
    ]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url=url)

    def parse(self, response, **kwargs):
        for location in response.json():
            item = DictParser.parse(location)
            item["branch"] = item.pop("name").removeprefix("Lager 157 ")
            item["lat"] = location["address"]["latitude"]
            item["lon"] = location["address"]["longitude"]
            oh = OpeningHours()
            weekdays = location["openingHoursWeekdays"].strip()
            if weekdays[0].isalpha():
                oh.add_ranges_from_string(weekdays)
            else:
                open_time, close_time = [t.strip() for t in weekdays.split("-")]
                oh.add_days_range(DAYS_WEEKDAY, open_time, close_time, time_format=["%H:%M", "%H"])
            for day, key in [("Sa", "openingHoursSaturday"), ("Su", "openingHoursSunday")]:
                value = location[key].strip()
                if value.lower() in ("geschlossen", "lukket"):
                    oh.set_closed(day)
                elif value:
                    open_time, close_time = [t.strip() for t in value.split("-")]
                    oh.add_range(day, open_time, close_time, time_format=["%H:%M", "%H"])
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
