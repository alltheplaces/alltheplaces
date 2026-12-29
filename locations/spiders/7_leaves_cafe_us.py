import re
from typing import Iterable

import chompjs
from scrapy.http import Response, TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class SevenLeavesCafeUSSpider(JSONBlobSpider):
    name = "7_leaves_cafe_us"
    item_attributes = {"brand": "7 Leaves Cafe", "brand_wikidata": "Q118480682"}
    allowed_domains = ["7leavescafe.com"]
    start_urls = ["https://7leavescafe.com/locations"]

    def extract_json(self, response: Response) -> list[dict]:
        stores = chompjs.parse_js_object(response.text[re.search(r"STORES\s*=\s*", response.text).end() :])
        coords = chompjs.parse_js_object(response.text[re.search(r"COORDS\s*=\s*", response.text).end() :])
        for store in stores:
            store["lat"], store["lon"] = coords[store["name"]]
        return stores

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature.get("soon"):
            return
        item["ref"] = feature["name"]
        item["branch"] = item.pop("name")
        item["addr_full"] = feature["addr"]
        if match := re.fullmatch(r"(.+), ([^,]+), ([A-Z]{2}),? (\d{5})", item["addr_full"]):
            item["street_address"], item["city"], item["state"], item["postcode"] = match.groups()
        item["opening_hours"] = OpeningHours()
        for days, times in feature["schedule"]:
            item["opening_hours"].add_ranges_from_string(f"{days} {times}")
        apply_category(Categories.CAFE, item)
        yield item
