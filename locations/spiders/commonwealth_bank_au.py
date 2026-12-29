from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import city_locations
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class CommonwealthBankAUSpider(Spider):
    name = "commonwealth_bank_au"
    item_attributes = {"brand": "Commonwealth Bank", "brand_wikidata": "Q285328"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        for city in city_locations("AU", 1500):
            for type in ["branches", "atms"]:
                yield JsonRequest(
                    f"https://www.commbank.com.au/retail/netbank/find-us/api/{type}/findByLocation",
                    data={"latitude": city["latitude"], "longitude": city["longitude"], "top": 1000},
                    callback=self.parse_location,
                )

    def parse_location(self, response, **kwargs):
        for location in response.json():
            location["street_address"] = merge_address_lines([location.pop("street1"), location.pop("street2")])
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["city"] = location.get("suburb")

            item["opening_hours"] = OpeningHours()
            for day in location["operationDays"]:
                item["opening_hours"].add_range(day["daysOfWeek"], day["open"], day["close"], time_format="%I:%M%p")

            if "atms" in response.url:
                apply_category(Categories.ATM, item)
            else:
                apply_category(Categories.BANK, item)

            yield item
