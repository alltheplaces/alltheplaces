from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class LukoilTRSpider(JSONBlobSpider):
    name = "lukoil_tr"
    item_attributes = {"brand": "Lukoil", "brand_wikidata": "Q329347", "name": "Lukoil"}
    start_urls = ["https://www.lukoil.com.tr/Station/GetAllStationsAjax"]
    locations_key = "data"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["trCode"]
        item["operator"] = feature["stationName"]
        item["state"] = feature["city"]
        item["city"] = feature["district"]
        apply_category(Categories.FUEL_STATION, item)
        yield item
