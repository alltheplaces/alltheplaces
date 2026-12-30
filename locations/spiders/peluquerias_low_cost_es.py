import json
from typing import Iterable

from scrapy.http import TextResponse

from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider


class PeluqueriasLowCostESSpider(AgileStoreLocatorSpider):
    name = "peluquerias_low_cost_es"
    item_attributes = {"brand": "Peluquería Low Cost", "brand_wikidata": "Q115775082"}
    allowed_domains = ["peluqueriaslowcost.com"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Salons without published hours have "0" for every day
        if all(hours == "0" for hours in json.loads(feature["open_hours"]).values()):
            item["opening_hours"] = None
        item["lat"] = feature["lat"].replace(",", ".")
        item["lon"] = feature["lng"].replace(",", ".")
        yield item
