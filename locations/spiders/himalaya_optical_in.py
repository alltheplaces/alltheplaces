from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storeify import StoreifySpider


class HimalayaOpticalINSpider(StoreifySpider):
    name = "himalaya_optical_in"
    item_attributes = {"name": "Himalaya Optical", "brand": "Himalaya Optical", "brand_wikidata": "Q142415753"}
    api_key = "himalaya-optical.myshopify.com"
    domain = "https://himalayaoptical.com"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").split(" ", 2)[-1]
        if feature["properties"]["thumbnail"].startswith("/"):
            item["image"] = "https://sl.storeify.app" + feature["properties"]["thumbnail"]
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
