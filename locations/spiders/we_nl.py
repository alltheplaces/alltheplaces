import re

import scrapy

from locations.dict_parser import DictParser
from locations.hours import DAYS_EN, OpeningHours


class WeNLSpider(scrapy.Spider):
    name = "we_nl"
    item_attributes = {"brand": "WE", "brand_wikidata": "Q1987861"}
    start_urls = [
        "https://www.wefashion.nl/s/WE-NL/dw/shop/v20_9/stores?client_id=f2fbfde0-02ea-4ad8-8864-5b6e62ad8c65&country_code=NL&longitude=52.1326&latitude=5.2913&count=200"
    ]

    def parse(self, response):
        for store in response.json().get("data"):
            opening_hours = OpeningHours()
            for day, start, end in re.findall(r"(\w+),(\d+:\d+)-(\d+:\d+)", store["store_hours"]):
                opening_hours.add_range(DAYS_EN[day.capitalize()], start, end)
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            item["street"] = item.pop("street_address")
            item["housenumber"] = store["address2"]
            item["opening_hours"] = opening_hours
            yield item
