from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class EarlOfSandwichSpider(JSONBlobSpider):
    name = "earl_of_sandwich"
    item_attributes = {"name": "Earl of Sandwich", "brand": "Earl of Sandwich", "brand_wikidata": "Q5326366"}
    allowed_domains = ["earlofsandwichusa.com"]
    start_urls = ["https://earlofsandwichusa.com/locations/"]

    def extract_json(self, response: TextResponse):
        store_data = chompjs.parse_js_object(response.xpath('//*[@id = "ee-toolkit-location-js-extra"]/text()').get())
        return store_data.get("locations")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.FAST_FOOD, item)
        yield item
