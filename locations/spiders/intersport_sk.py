from typing import Any
from urllib.parse import urljoin

import scrapy
from scrapy.http import Response

from locations.dict_parser import DictParser
from locations.hours import DAYS_EN, OpeningHours


class IntersportSKSpider(scrapy.Spider):
    name = "intersport_sk"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://api-app1.intersport.sk/shops/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for store in response.json()["data"]["stores"]:
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("INTERSPORT ")
            if hours := store.get("openingHours"):
                item["opening_hours"] = OpeningHours()
                for day, periods in hours.items():
                    if not periods or day.capitalize() not in DAYS_EN:
                        continue
                    for shift in ("First", "Second"):
                        if start := periods.get(f"from{shift}"):
                            item["opening_hours"].add_range(DAYS_EN[day.capitalize()], start, periods[f"to{shift}"])
            item["website"] = urljoin("https://www.intersport.sk/shop/", item["website"])

            yield item
