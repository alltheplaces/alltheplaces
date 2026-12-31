import json
from typing import Any, Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class JacobAndCompanySpider(JSONBlobSpider):
    name = "jacob_and_company"
    item_attributes = {"brand": "Jacob & Co", "brand_wikidata": "Q18153652", "name": "Jacob & Co"}
    # Each page includes all earlier ones, 100 stores per page
    start_urls = ["https://jacobandco.com/stores?page=10"]
    name_is_branch = True

    def extract_json(self, response: Response) -> list[dict]:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        return [store for stores in DictParser.iter_matching_keys(data, "stores") for store in stores]

    def post_process_item(self, item: Feature, response: Response, store: dict, **kwargs: Any) -> Iterable[Feature]:
        if not item["branch"].startswith("Jacob & Co. "):  # Also lists multi-brand retailers
            return
        item["ref"] = store["handle"]
        item["branch"] = item["branch"].removeprefix("Jacob & Co. ")
        item["street_address"] = item.pop("street")
        item["website"] = f"https://jacobandco.com/stores/{store['handle']}"
        item["image"] = store["image"]["url"]
        if item["city"] == "Hanoi":  # Source has the coordinates of Ho Chi Minh City
            item["lat"] = item["lon"] = None
            item["country"] = "VN"
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
