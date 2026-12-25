import json
import re
from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import Request

from locations.categories import Extras, apply_yes_no
from locations.dict_parser import DictParser


class MaxSpider(Spider):
    name = "max"
    item_attributes = {"brand": "Max", "brand_wikidata": "Q1912172"}

    async def start(self) -> AsyncIterator[Request]:
        start_urls = {
            "SE": "https://www.max.se/hitta-max/restauranger/",
            "DK": "https://www.max.dk/find-max/restauranter/",
            "NO": "https://www.maxhamburger.no/finn-max/finn-max/",
            "PL": "https://www.maxpremiumburgers.pl/znajdz-max/restauracje/",
        }
        for country, url in start_urls.items():
            yield Request(url, cb_kwargs={"country": country})

    def parse(self, response, country=None):
        raw_data = response.xpath("//*[contains(text(),'latitude')]").get().replace("\\", "")
        for location in json.loads(re.search(r"\"restaurants\":\s*(.*?),\s*\"filters", raw_data).group(1)):
            item = DictParser.parse(location)
            item["website"] = response.urljoin(location.get("href"))
            apply_yes_no(Extras.DRIVE_THROUGH, item, location["driveIn"])

            yield item
