from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature


class IntersportCentralEuropeSpider(Spider):
    """Intersport Austria's store platform, shared by its AT, CZ, HU and SK sites"""

    name = "intersport_central_europe"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    countries = ["at", "cz", "hu", "sk"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        for country in self.countries:
            yield JsonRequest(f"https://api-app1.intersport.{country}/shops/", cb_kwargs={"country": country})

    def parse(self, response: Response, country: str, **kwargs: Any) -> Iterable[Feature]:
        for store in response.json()["data"]["stores"]:
            item = DictParser.parse(store)
            item["ref"] = store["sysname"]
            item["branch"] = item.pop("name").removeprefix("INTERSPORT ")
            item["country"] = country.upper()
            item["website"] = f"https://www.intersport.{country}/shop/{store['url']}/"

            # Every day empty means no hours on file (resort and ski-lift shops, some mall stores), not closed
            if (hours := store["openingHours"]) and any(hours.get(day.lower()) for day in DAYS_FULL):
                item["opening_hours"] = self.parse_opening_hours(hours)

            apply_category(Categories.SHOP_SPORTS, item)
            yield item

    def parse_opening_hours(self, hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in DAYS_FULL:
            if not (times := hours.get(day.lower())):
                oh.set_closed(day)
                continue
            for shift in ("First", "Second"):
                if times.get(f"from{shift}") and times.get(f"to{shift}"):
                    oh.add_range(day, times[f"from{shift}"], times[f"to{shift}"])
        return oh
