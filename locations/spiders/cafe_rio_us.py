from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class CafeRioUSSpider(Spider):
    name = "cafe_rio_us"
    item_attributes = {"brand": "Cafe Rio", "brand_wikidata": "Q5017108"}
    allowed_domains = ["ncr.trinitip.caferio-core.com"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://ncr.trinitip.caferio-core.com/v1/sites/find",
            data={
                "customAttributes": ["mobilePickup", "punchhLocationId", "cateringAttributes", "freedompay"],
                "fields": ["address", "contact", "hours", "referenceId", "timeZone", "description"],
            },
            headers={
                "X-Trinitip-App-Installation-Id": "5fb4492158dcd50009c97f45",
                "x-trinitip-api-key": "5fb44823a9d0ae5e4df93daf",
            },
        )

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.json()["pageContent"]:
            if location["referenceId"] in ("9997", "9999", "99992"):  # Corporate test labs, not restaurants
                continue
            item = DictParser.parse(location)
            item["ref"] = location["referenceId"]
            item["branch"] = location["enterpriseUnitName"]
            item["name"] = None
            item["phone"] = location["contact"]["phoneNumber"]

            oh = OpeningHours()
            for rule in location["hours"]:
                day = sanitise_day(rule["open"]["day"])
                if rule["open"]["time"] == rule["close"]["time"] == "0000":
                    oh.set_closed(day)
                else:
                    oh.add_range(day, rule["open"]["time"], rule["close"]["time"], time_format="%H%M")
            item["opening_hours"] = oh

            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "mexican"
            yield item
