from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class SasolZASpider(Spider):
    name = "sasol_za"
    item_attributes = {
        "brand": "Sasol",
        "brand_wikidata": "Q905998",
    }
    start_urls = ["https://locator.sasol.com/"]

    def parse(self, response: TextResponse) -> AsyncIterator[Any]:
        client_id = response.xpath('//*[@class="LB_StoreLocator"]/@id').get()
        yield JsonRequest(
            url=f"https://api.locationbank.net/storelocator/StoreLocatorAPI?clientId={client_id}",
            callback=self.parse_locations,
        )

    def parse_locations(self, response: TextResponse) -> AsyncIterator[Any]:
        for location in response.json().get("locations"):
            item = DictParser.parse(location)
            try:
                oh = OpeningHours()
                for day_time in location.get("regularHours"):
                    if day_time.get("isOpen") == True:
                        day = day_time.get("openDay")
                        open_time = day_time.get("openTime")
                        close_time = day_time.get("closeTime")
                        if close_time == "00:00":
                            close_time = "23:59"
                        oh.add_range(day, open_time, close_time)
                item["opening_hours"] = oh
            except:
                pass
            apply_category(Categories.FUEL_STATION, item)
            yield item
