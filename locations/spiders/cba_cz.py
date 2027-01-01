import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CbaCZSpider(JSONBlobSpider):
    name = "cba_cz"
    item_attributes = {"brand": "CBA", "brand_wikidata": "Q779845"}
    start_urls = ["https://cba.cz/prodejny.json"]

    def post_process_item(self, item: Feature, response: Response, location: dict) -> Iterable[Feature]:
        item["ref"] = location["i"]
        # Many shops are only called "groceries" or "general store".
        if location["n"] not in ("Potraviny", "Smíšené zboží"):
            item["branch"] = location["n"]
        item["addr_full"] = location["a"]
        item["city"] = location["o"]
        if postcode := re.search(r"\b(\d{3}) ?(\d{2})\b(?!/)", location["a"]):
            item["postcode"] = " ".join(postcode.groups())
        item["lat"] = location["y"]
        item["lon"] = location["x"]
        item["website"] = f'https://cba.cz/prodejna/{location["s"]}'
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
