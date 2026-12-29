import math
from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import Request

from locations.items import Feature

API = "https://www.edwardjones.com/api/v3/financial-advisor/results?q=66101&distance=5000&distance_unit=mi&searchtype=2&page={}"
HEADERS = {"Referer": "https://www.edwardjones.com/"}


class EdwardJonesSpider(Spider):
    name = "edward_jones"
    item_attributes = {"brand": "Edward Jones", "brand_wikidata": "Q5343830"}
    allowed_domains = ["www.edwardjones.com"]

    async def start(self) -> AsyncIterator[Request]:
        yield Request(API.format(1), headers=HEADERS, cb_kwargs={"page": 1})

    def parse(self, response, page):
        data = response.json()
        if page == 1:
            for next_page in range(2, math.ceil(data["resultCount"] / data["itemsPerPage"]) + 1):
                yield Request(API.format(next_page), headers=HEADERS, cb_kwargs={"page": next_page})
        for advisor in data["results"]:
            item = Feature()
            item["website"] = item["ref"] = "https://www.edwardjones.com" + advisor["faUrl"]
            item["name"] = advisor["faName"]
            item["street_address"] = advisor["address"].removesuffix(
                f", {advisor['faCity']}, {advisor['faState']} {advisor['faZipCode']}"
            )
            item["city"] = advisor["faCity"]
            item["state"] = advisor["faState"]
            item["postcode"] = advisor["faZipCode"]
            item["country"] = advisor["faCountry"]
            item["phone"] = advisor["phone"]
            item["image"] = advisor["faImage"]
            item["lat"] = advisor["lat"]
            item["lon"] = advisor["lon"]
            yield item
