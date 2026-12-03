from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class SasolZASpider(Spider):
    name = "sasol_za"
    item_attributes = {"brand": "Sasol", "brand_wikidata": "Q905998"}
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
            item["branch"] = item.pop("name").replace("Sasol", "")
            try:
                oh = OpeningHours()
                for rule in location.get("regularHours"):
                    if rule["isOpen"]:
                        oh.add_range(
                            rule["openDay"],
                            rule["openTime"],
                            "23:59" if rule["closeTime"] == "00:00" else rule["closeTime"],
                        )
                    else:
                        oh.set_closed(rule["openDay"])
                item["opening_hours"] = oh
            except Exception:
                pass
            apply_category(Categories.FUEL_STATION, item)
            yield item
