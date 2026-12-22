from typing import AsyncIterator, Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FROM_SUNDAY, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class SaintMaclouFRSpider(JSONBlobSpider):
    name = "saint_maclou_fr"
    item_attributes = {"brand": "Saint-Maclou", "brand_wikidata": "Q3462843"}
    start_urls = ["https://www.saint-maclou.com/api/storeLocator/search"]
    locations_key = "stores"

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url=self.start_urls[0],
            data={"searchTerm": "", "onlyLeadCapableStores": False},
            method="POST",
        )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["value"]
        item["branch"] = feature["label"]
        item["street_address"] = item.pop("addr_full")
        item["website"] = "https://www.saint-maclou.com" + feature["slug"]
        oh = OpeningHours()
        for day, ranges in zip(DAYS_FROM_SUNDAY, feature["usualHours"]):
            for r in ranges:
                oh.add_range(day, r["start"], r["end"])
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_FLOORING, item)
        yield item
