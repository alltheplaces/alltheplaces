from typing import Any, AsyncIterator

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class DavidYurmanSpider(StructuredDataSpider):
    name = "david_yurman"
    item_attributes = {"brand": "David Yurman", "brand_wikidata": "Q5241390"}
    name_is_branch = True
    time_format = "%I:%M %p"

    async def start(self) -> AsyncIterator[Any]:
        yield Request(
            url="https://www.davidyurman.com/on/demandware.store/Sites-davidyurman-Site/en_US/Stores-AllStoresGrouped?jsLoad=true",
            callback=self.parse,
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for url in response.css(".boutiques-grouping .gsc-store-name-anchor::attr(href)").getall():
            yield response.follow(url, callback=self.parse_sd)

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["ref"] = response.css("[data-store-id]::attr(data-store-id)").get()
        if item.get("image") and any(generic in item["image"] for generic in ("DYLogo", "dy-default-store")):
            item["image"] = None
        if item.get("state") == "France":  # Paris store puts the country in addressRegion
            item["state"] = None
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
