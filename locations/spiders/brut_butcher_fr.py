import json
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class BrutButcherFRSpider(Spider):
    name = "brut_butcher_fr"
    item_attributes = {"brand": "Brut Butcher", "brand_wikidata": "Q100324445"}
    allowed_domains = ["www.brutbutcher.com"]
    start_urls = ["https://www.brutbutcher.com/trouver-mon-bb/"]

    def parse(self, response: Response) -> Iterable[Request]:
        script = response.xpath('//script[contains(text(), "marker_link_src")]/text()').get()
        if not script:
            return
        key = '"markers":'
        pos = script.find(key)
        if pos == -1:
            return
        markers, _ = json.JSONDecoder().raw_decode(script, pos + len(key))
        for marker in markers:
            url = (marker.get("params") or {}).get("marker_link_src")
            if url:
                yield Request(url, callback=self.parse_store, cb_kwargs={"marker": marker})

    def parse_store(self, response: Response, marker: dict) -> Iterable[Feature]:
        item = LinkedDataParser.parse(response, "FastFoodRestaurant")
        if item is None:
            item = Feature(
                addr_full=marker.get("address"),
                website=response.url,
            )
        item["ref"] = str(marker["id"])
        item["lat"] = marker["coord_x"]
        item["lon"] = marker["coord_y"]
        item["branch"] = marker["title"].strip()
        item["name"] = self.item_attributes["brand"]
        item["country"] = item.get("country") or "FR"
        apply_category(Categories.FAST_FOOD, item)
        yield item
