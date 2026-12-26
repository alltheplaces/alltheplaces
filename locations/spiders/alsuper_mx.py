from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

BRANDS = {
    "ALSUPER": "Alsuper",
    "ALSUPER_PLUS": "Alsuper Plus",
    "FRESH_MARKET": "Alsuper Fresh Market",
}


class AlsuperMXSpider(JSONBlobSpider):
    name = "alsuper_mx"
    item_attributes = {"brand": "Alsuper", "brand_wikidata": "Q6051516"}
    allowed_domains = ["prod.alsuperapi.com"]
    start_urls = ["https://prod.alsuperapi.com/stores?state=&city=&store_type=&delivery=&ecommerce=&plaza="]
    locations_key = "data"

    def pre_process_data(self, feature: dict) -> None:
        feature["id"] = feature.pop("branch_id")
        feature["lat"], feature["lon"] = feature.pop("geozone").split(", ")
        city, _, state = feature["city"].partition(",")
        feature["city"] = " ".join(city.split()).title()
        feature["state"] = " ".join(state.split()).title()

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["brand"] = BRANDS[feature["store_type"]]
        item["branch"] = item.pop("name").removeprefix(item["brand"]).strip()
        item["street_address"] = item.pop("addr_full")
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
