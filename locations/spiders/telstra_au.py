from typing import Any, AsyncIterator

from requests import Response
from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours


class TelstraAUSpider(Spider):
    name = "telstra_au"
    item_attributes = {"brand": "Telstra", "brand_wikidata": "Q721162"}

    @staticmethod
    def make_request(offset: int) -> JsonRequest:
        return JsonRequest(
            url="https://prod.okapi.ogw.evolve.okapi.telstra.com/tcom-ext/v1/geo/shops/list",
            headers={"source": "tcom"},
            data={
                "point": {"lat": -33.8623359, "lon": 151.2091989},
                "radius": 10000,
                "pagination": {"size": 50, "from": offset},
            },
        )

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield self.make_request(0)

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = response.json()
        for location in data["results"]["features"]:
            location["street_address"] = location.pop("address")
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["ref"] = location["storecode"]

            hours = OpeningHours()
            for day in DAYS_FULL:
                rule = location[f"hrs_{day.lower()[:3]}"]
                if rule == "Closed":
                    hours.set_closed(day)
                elif rule:
                    opening, closing = rule.split(" - ", maxsplit=1)
                    hours.add_range(day, opening, closing, time_format="%I:%M %p")
            item["opening_hours"] = hours
            apply_category(Categories.SHOP_MOBILE_PHONE, item)
            yield item

        pagination = data["pagination"]
        next_offset = pagination["from"] + pagination["count"]
        if next_offset < pagination["total"]:
            yield self.make_request(next_offset)
