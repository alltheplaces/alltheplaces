from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import clean_address


class TheCoffeeClubAUSpider(Spider):
    name = "the_coffee_club_au"
    item_attributes = {"brand": "The Coffee Club", "brand_wikidata": "Q7726599"}
    allowed_domains = ["api.mdkl.com.au"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://api.mdkl.com.au/api/v1/public-profiles/brand/77A9BEE2-CD82-4587-ACD2-D22309A43DD8"
        )

    def parse(self, response):
        for location in response.json():
            item = DictParser.parse(location)
            item["ref"] = location["storeNumber"]
            item["street_address"] = clean_address([location["addressLine1"], location["addressLine2"]])
            item["website"] = "https://coffeeclub.com.au/pages/store-details?id=" + location["id"]
            item["branch"] = item.pop("name").removeprefix("TCC - ")
            item["opening_hours"] = OpeningHours()
            for day_hours in location["openingHours"]:
                if day_hours["closed"]:
                    continue
                item["opening_hours"].add_range(
                    day_hours["dayName"],
                    day_hours["displayHours"].split(" - ", 1)[0],
                    day_hours["displayHours"].split(" - ", 1)[1],
                    "%I:%M %p",
                )
            yield item
