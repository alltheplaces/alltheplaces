from typing import Any, AsyncIterator

import scrapy
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.spiders.kfc_us import KFC_SHARED_ATTRIBUTES


class KfcSGSpider(scrapy.Spider):
    name = "kfc_sg"
    item_attributes = KFC_SHARED_ATTRIBUTES
    api_url = "https://api.kfc.com.sg/stores/All/locateusStores"

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.kfc.com.sg/api/session/init",
            data={},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        token = response.json()["token"]
        yield JsonRequest(
            url=self.api_url,
            headers={"Authorization": f"Bearer {token}"},
            callback=self.parse_locations,
        )

    def parse_locations(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            item = DictParser.parse(location)
            item["ref"] = location["restaurantNumber"]
            item.pop("name", None)
            item["branch"] = next((entry["value"] for entry in location["name"] if entry["lang"] == "en"), None)
            item["addr_full"] = next((entry["value"] for entry in location["address"] if entry["lang"] == "en"), None)
            item["country"] = next((entry["value"] for entry in location["country"] if entry["lang"] == "en"), None)
            item.pop("state")
            item.pop("city")

            opening_hours = " ".join(
                f"{DAYS_FROM_SUNDAY[entry['dayofweek']]} {entry['openCloseHour']}"
                for entry in location["displayOperatingHours"]["dinein"]
            )
            oh = OpeningHours()
            oh.add_ranges_from_string(opening_hours)
            item["opening_hours"] = oh

            apply_category(Categories.FAST_FOOD, item)
            yield item
