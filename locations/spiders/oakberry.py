import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class OakberrySpider(JSONBlobSpider):
    name = "oakberry"
    item_attributes = {"brand": "Oakberry Açaí bowls", "brand_wikidata": "Q104870840"}
    start_urls = ["https://www.oakberry.com/"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        stores = DictParser.get_nested_key(
            json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get()), "stores"
        )
        return [store for store in stores if not store["isDisabled"] and not store["isComingSoon"]]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["street_address"] = item.pop("street", None)
        if feature.get("googleBusinessId"):
            item["extras"]["ref:google:place_id"] = feature["googleBusinessId"]
        apply_category(Categories.FAST_FOOD, item)
        yield item
