import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class EverbowlUSSpider(Spider):
    name = "everbowl_us"
    item_attributes = {"brand": "Everbowl", "brand_wikidata": "Q108194281"}
    start_urls = ["https://www.everbowl.com/acai-bowl-locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        websites = {}
        for grid_item in response.xpath('//*[contains(@class, "jet-listing-grid__item")]'):
            if post_id := grid_item.xpath("@data-post-id").get():
                websites[int(post_id)] = grid_item.xpath(".//a/@href").get()

        markers = json.loads(response.xpath("//@data-markers").get())
        for marker in markers:
            location = marker["latLang"]
            item = Feature()
            item["ref"] = str(marker["id"])
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            item["street_address"] = f"{location['street_number']} {location['street_name']}"
            item["city"] = location["city"]
            item["state"] = location["state_short"]
            item["postcode"] = location["post_code"]
            item["website"] = websites.get(marker["id"])
            item["extras"]["ref:google:place_id"] = location["place_id"]
            apply_category(Categories.FAST_FOOD, item)
            yield item
