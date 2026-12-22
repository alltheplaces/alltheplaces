from typing import Any, AsyncIterator, Iterable

from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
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

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Millies Cookies ")
        item.pop("website")
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
