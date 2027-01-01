import json
from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import Request

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class WoodiesIESpider(Spider):
    name = "woodies_ie"
    item_attributes = {"brand": "Woodie's", "brand_wikidata": "Q25344847"}

    async def start(self) -> AsyncIterator[Request]:
        payload = {
            "query": "{ stores { name url address city state phone latitude longitude opening_hours { day time } } }"
        }
        yield Request(
            url="https://www.woodies.ie/graphql",
            method="POST",
            body=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            callback=self.parse,
        )

    def parse(self, response):
        for location in response.json()["data"]["stores"]:
            location["street_address"] = location.pop("address")
            if " - " in location["state"]:
                location["state"], location["postcode"] = location["state"].split(" - ")
            item = DictParser.parse(location)
            item["ref"] = location["url"].removeprefix("/storelocator/")
            item["branch"] = item.pop("name")
            item["website"] = "https://www.woodies.ie" + location["url"]
            oh = OpeningHours()
            for entry in location["opening_hours"]:
                if entry["time"] == "Closed":
                    oh.set_closed(entry["day"])
                else:
                    open_time, close_time = entry["time"].split(" - ")
                    oh.add_range(entry["day"], open_time, close_time, time_format="%H:%M")
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_DOITYOURSELF, item)
            yield item
