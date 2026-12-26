from typing import Iterable

from scrapy.http import Response

from locations.items import Feature
from locations.storefinders.sowind import SowindSpider


class UlysseNardinSpider(SowindSpider):
    name = "ulysse_nardin"
    item_attributes = {"brand": "Ulysse Nardin", "brand_wikidata": "Q690001", "name": "Ulysse Nardin"}
    start_urls = ["https://www.ulysse-nardin.com/boutiques"]

    def post_process_item(self, item: Feature, response: Response, store: dict) -> Iterable[Feature]:
        if item["ref"] == "MTI0OA==":  # Source coordinates are in the open sea
            item["lat"] = item["lon"] = None
        yield item
