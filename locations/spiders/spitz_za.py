from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, Request, TextResponse

from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class SpitzZASpider(JSONBlobSpider):
    name = "spitz_za"
    allowed_domains = ["www.spitz.co.za"]
    item_attributes = {"brand": "Spitz", "brand_wikidata": "Q116620967"}
    locations_key = ["data", "nearest"]
    requires_proxy = True

    async def start(self) -> AsyncIterator[JsonRequest | Request]:
        yield JsonRequest(
            url="https://www.spitz.co.za/apps/cb/proximity/api/resolve",
            data={"latitude": -29.1128, "longitude": 26.2114, "limit": 200},
        )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = f'https://www.spitz.co.za/pages/store-details?store={item["name"].lower().replace(" ","-")}'
        item["street_address"] = item.pop("addr_full")
        yield item
