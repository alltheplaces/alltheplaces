from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature


class IntersportAdriaSpider(Spider):
    """Intersport's shared store platform for its BA, HR, ME and SI sites"""

    name = "intersport_adria"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    countries = ["ba", "hr", "me", "si"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for country in self.countries:
            yield JsonRequest(
                f"https://www.intersport.{country}/api/intersport/shared/Api/fetchAllPhysicalStores",
                data={},
                cb_kwargs={"country": country},
            )

    def parse(self, response: Response, country: str, **kwargs: Any) -> Iterable[Feature]:
        for store in response.json():
            item = Feature()
            item["ref"] = str(store["id"])
            item["branch"] = store["name"].removeprefix("INTERSPORT ")
            item["street_address"] = store["address"]["street"]
            item["postcode"] = store["address"]["postCode"]["zip"]
            item["city"] = store["address"]["postCode"]["city"]
            item["country"] = country.upper()
            item["lat"] = store["location"]["latitude"]
            item["lon"] = store["location"]["longitude"]
            item["phone"] = store["phone"]
            item["email"] = store["email"]
            item["website"] = f"https://www.intersport.{country}/store/{store['urlKey']}"

            item["opening_hours"] = OpeningHours()
            for day in DAYS_FULL:
                shifts = store["workingTimes"].get(day.lower())
                if shifts == []:
                    item["opening_hours"].set_closed(day)
                for shift in shifts or []:
                    item["opening_hours"].add_range(
                        day,
                        "{hours:02}:{minutes:02}".format(**shift["openingTime"]),
                        "{hours:02}:{minutes:02}".format(**shift["closingTime"]),
                    )

            apply_category(Categories.SHOP_SPORTS, item)
            yield item
