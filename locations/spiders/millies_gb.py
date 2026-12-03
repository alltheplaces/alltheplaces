from typing import Any, AsyncIterator

from scrapy.http import JsonRequest

from locations.json_blob_spider import JSONBlobSpider


class MilliesGBSpider(JSONBlobSpider):
    name = "millies_gb"
    item_attributes = {"brand": "Millie's Cookies", "brand_wikidata": "Q1935533"}
    allowed_domains = ["www.milliescookies.com"]
    locations_key = "stores"

    async def start(self) -> AsyncIterator[Any]:
        yield JsonRequest(
            url="https://www.milliescookies.com/api/n/locateStore",
            data={"address": "Leeds", "maxDistance": 2000, "verbosity": 3, "limit": 100},
        )
