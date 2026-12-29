import re
from typing import AsyncIterator

from scrapy.http import JsonRequest, Request

from locations.spiders.john_lewis_gb import JohnLewisGBSpider
from locations.structured_data_spider import StructuredDataSpider


class ReissGBSpider(StructuredDataSpider):
    name = "reiss_gb"
    item_attributes = {"brand": "Reiss", "brand_wikidata": "Q7310479"}
    allowed_domains = ["www.reiss.com"]
    start_urls = ["https://www.reiss.com/storelocator/data/stores"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url=url)

    def parse(self, response):
        for location in response.json()["Stores"]:
            yield Request(
                url="https://www.reiss.com/storelocator/{}/{}".format(
                    location["NA"].lower().replace(" ", ""), location["BR"]
                ),
                meta={"id": location["BR"]},
                callback=self.parse_sd,
            )

    def post_process_item(self, item, response, ld_data, **kwargs):
        if m := re.search(r"\"&daddr=\"\s*\+\s*(-?\d+\.\d+)\s*\+\s*\",\"\s*\+\s*(-?\d+\.\d+);", response.text):
            item["lat"], item["lon"] = m.groups()
        item["ref"] = response.meta["id"]
        item["website"] = response.url
        item.pop("facebook", None)
        item.pop("twitter", None)
        if "John Lewis" in item["name"]:
            item["located_in"] = JohnLewisGBSpider.item_attributes["brand"]
            item["located_in_wikidata"] = JohnLewisGBSpider.item_attributes["brand_wikidata"]
        elif "Fenwick" in item["name"]:
            item["located_in"] = "Fenwick"
            item["located_in_wikidata"] = "Q5443673"
        elif "Selfridges" in item["name"]:
            item["located_in"] = "Selfridges"
            item["located_in_wikidata"] = "Q1475656"
        item["branch"] = item.pop("name").removeprefix("Reiss ")
        yield item
