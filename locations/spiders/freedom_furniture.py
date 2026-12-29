from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class FreedomFurnitureSpider(Spider):
    name = "freedom_furniture"
    item_attributes = {"brand": "Freedom", "brand_wikidata": "Q5500546"}
    allowed_domains = ["api-prod.freedom.com.au"]
    start_urls = [
        "https://api-prod.freedom.com.au/greenlitrest/v2/freedomfurniture/stores/country/AU?fields=FULL&lang=en&curr=AUD",
        "https://api-prod.freedom.com.au/greenlitrest/v2/freedomnewzealand/stores/country/NZ?fields=FULL&lang=en&curr=NZD",
    ]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url=url, callback=self.parse)

    def parse(self, response):
        for location in response.json()["pointOfServices"]:
            location.update(location.pop("address"))
            item = DictParser.parse(location)
            item.pop("name")
            item["branch"] = location["displayName"]
            if item["country"] == "NZ":
                item.pop("state")
                item["website"] = "https://www.freedomfurniture.co.nz/store-finder/stores/" + item["ref"]
            elif item["country"] == "AU":
                item["state"] = location["region"]["name"]
                item["website"] = "https://www.freedom.com.au/store-finder/stores/" + item["ref"]

            oh = OpeningHours()
            oh.add_ranges_from_sap_dict(location)
            if oh:
                item["opening_hours"] = oh

            apply_category(Categories.SHOP_FURNITURE, item)
            yield item
