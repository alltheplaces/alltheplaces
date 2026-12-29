from datetime import date
from typing import Any, AsyncGenerator, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class DerBeckDESpider(Spider):
    name = "der_beck_de"
    item_attributes = {"brand": "Der Beck", "brand_wikidata": "Q1192443"}
    allowed_domains = ["www.der-beck.de"]

    def make_request(self, skip: int) -> JsonRequest:
        return JsonRequest(
            url="https://www.der-beck.de/Catalog/GetStoresCore",
            data={
                "itemId": "",
                "city": "",
                "street": "",
                "postalcode": "",
                "range": 500,
                "customFilters": "",
                "isChangeStoreOnly": False,
                "userLatitude": 49.5897,
                "userLongitude": 11.0119,
                "take": 10,
                "skip": skip,
            },
        )

    async def start(self) -> AsyncIterator[Any]:
        yield self.make_request(0)

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = response.json()
        for store in data["Stores"]:
            if "INAKTIV" in store["NumericInfos"]:
                continue
            item = Feature()
            item["ref"] = store["Id"]
            item["lat"] = store["Latitude"]
            item["lon"] = store["Longitude"]
            item["street_address"] = store["Address"]
            item["postcode"] = store["PostalCode"]
            item["city"] = store["City"]
            item["phone"] = store["PhoneNumber"]
            oh = OpeningHours()
            for entry in store["OpeningHours"]:
                day = DAYS[date.fromisoformat(entry["Date"][:10]).weekday()]
                if entry["OpeningHours"]:
                    for opens, closes in entry["OpeningHours"].items():
                        oh.add_range(day, opens, closes, time_format="%H:%M:%S")
                else:
                    oh.set_closed(day)
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_BAKERY, item)
            yield item
        if data["HasMore"]:
            yield self.make_request(data["Skip"] + data["Take"])
