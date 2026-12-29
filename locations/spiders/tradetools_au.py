from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class TradetoolsAUSpider(JSONBlobSpider):
    name = "tradetools_au"
    item_attributes = {"brand": "TradeTools", "brand_wikidata": "Q126167845", "name": "TradeTools"}
    start_urls = [
        "https://www.tradetools.com/graphql?query={storeLocations{items{id latitude longitude name phone pickup_location_code street_address:street city postcode}}}"
    ]
    locations_key = ["data", "storeLocations", "items"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["pickup_location_code"] == "BIG-COMMERCE-DEFAULT":
            return
        apply_category(Categories.SHOP_HARDWARE, item)
        yield item
