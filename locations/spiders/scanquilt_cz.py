import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class ScanquiltCZSpider(JSONBlobSpider):
    name = "scanquilt_cz"
    item_attributes = {"brand": "SCANquilt", "brand_wikidata": "Q54965259"}
    start_urls = ["https://www.scanquilt.cz/prodejny"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        return json.loads(response.xpath('//script[@type="application/ld+json"]/text()').get())["hasPOS"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Stores have no id or coordinates in the source.
        item["ref"] = item["branch"]
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(feature["openingHours"])
        yield item
