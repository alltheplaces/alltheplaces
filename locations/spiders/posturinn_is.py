import re
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_IS, OpeningHours
from locations.items import Feature


class PosturinnISSpider(Spider):
    name = "posturinn_is"
    item_attributes = {"operator": "Íslandspóstur", "operator_wikidata": "Q291809"}
    allowed_domains = ["api.mobiz.posturinn.is"]
    # Note: in Pósturinn's API a "PostBox" is a parcel locker, not a letter box.

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            "https://api.mobiz.posturinn.is/api/v1/locations?locationTypes=PostOffice", callback=self.parse_offices
        )
        yield JsonRequest(
            "https://api.mobiz.posturinn.is/api/v1/locations?locationTypes=PostBox", callback=self.parse_lockers
        )

    def parse_offices(self, response: Response) -> Any:
        for office in response.json():
            if office["notInUse"]:
                continue
            item = self.parse_location(office)
            item["branch"] = office["name"].removeprefix("Pósthús ")
            apply_category(Categories.POST_OFFICE, item)
            yield item

    def parse_lockers(self, response: Response) -> Any:
        for locker in response.json():
            if locker["notInUse"]:
                continue
            item = self.parse_location(locker)
            item["branch"] = locker["name"].removeprefix("Póstbox ")
            if locker["statusMessage"] == "Opið 24/7":
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
            apply_category(Categories.PARCEL_LOCKER, item)
            yield item

    def parse_location(self, location: dict) -> Feature:
        item = Feature()
        item["ref"] = location["id"]
        item["lat"], item["lon"] = location["latitude"], location["longitude"]
        item["street_address"] = location["address"]["street1"]
        item["postcode"] = location["address"]["postalCode"]
        item["city"] = location["address"]["city"]
        item["image"] = location["imageURL"]
        item["opening_hours"] = self.parse_hours(location["statusMessage"])
        return item

    @staticmethod
    def parse_hours(text: str) -> OpeningHours:
        # "mán - fim:  9:30-17, fös  9:30-16.", "Mán - fös:  9-12 og 13-17. Samstarfsaðili er Aldan verslun."
        oh = OpeningHours()
        oh.add_ranges_from_string(re.sub(r"\s+og\s+", ", ", text), days=DAYS_IS)
        return oh
