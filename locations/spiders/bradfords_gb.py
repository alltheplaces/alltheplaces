
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.hours import OpeningHours, DAYS_FULL
from locations.pipelines.address_clean_up import merge_address_lines


class BradfordsGBSpider(JSONBlobSpider):
    name = "bradfords_gb"
    item_attributes = {"name": "Bradfords", "brand": "Bradfords", "brand_wikidata": "Q17986044"}

    start_urls = [
        "https://www.bradfords.co.uk//branch/ajax/stores/qty/1/mode/locator/pcallow/1",
    ]
    locations_key = ["response"]


    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        apply_category(Categories.TRADE_BUILDING_SUPPLIES, item)
        yield item
