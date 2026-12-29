from typing import AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

DAYS_BY_NUMBER = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]


class YvesDelormeSpider(JSONBlobSpider):
    name = "yves_delorme"
    item_attributes = {"brand": "Yves Delorme", "brand_wikidata": "Q131196262", "name": "Yves Delorme"}
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest | Request]:
        yield JsonRequest(
            url="https://france.yvesdelorme.com/plugincompany_storelocator/storelocation/finderjson/",
            callback=self.parse,
        )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = item["website"] = feature.get("pageurl")
        apply_category(Categories.SHOP_HOUSEHOLD_LINEN, item)
        yield item
