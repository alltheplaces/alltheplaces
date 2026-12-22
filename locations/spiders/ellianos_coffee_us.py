from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class EllianosCoffeeUSSpider(JSONBlobSpider):
    name = "ellianos_coffee_us"
    item_attributes = {"brand": "Ellianos Coffee", "brand_wikidata": "Q131838287"}
    start_urls = ["https://sl-front.proguscommerce.com/api/locations?shopId=9893&shop=8b49e8-ez.myshopify.com"]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item.pop("name")
        item["street_address"] = item.pop("addr_full")
        if item.get("website") and not item["website"].startswith("http"):
            item["website"] = "https://" + item["website"]
        apply_category(Categories.CAFE, item)
        yield item
