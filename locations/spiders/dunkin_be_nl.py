import re
from typing import Iterable

import chompjs
from scrapy.http import Response, TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.dunkin_at import DUNKIN_SHARED_ATTRIBUTES


class DunkinBENLSpider(JSONBlobSpider):
    name = "dunkin_be_nl"
    item_attributes = DUNKIN_SHARED_ATTRIBUTES
    start_urls = ["https://www.dunkin.nl/locations"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        return [
            chompjs.parse_js_object(location)
            for location in re.findall(r'\{id:"[^"]+",name:.+?,kb_location_name:.*?\}', response.text)
        ]

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Dunkin' ").removeprefix("Dunkin ")
        item["street"] = location["address"]
        item["addr_full"] = location["full_address"]
        apply_category(Categories.FAST_FOOD, item)
        yield item
