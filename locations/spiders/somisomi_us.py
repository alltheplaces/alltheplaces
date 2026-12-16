from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class SomisomiUSSpider(JSONBlobSpider):
    name = "somisomi_us"
    item_attributes = {"brand": "SomiSomi", "brand_wikidata": "Q104879354"}
    start_urls = ["https://somisomi-website-default-rtdb.firebaseio.com/somisomi/address.json"]

    def pre_process_data(self, feature: dict) -> None:
        feature["street_address"] = merge_address_lines([feature.pop("street1"), feature.pop("street2", None)])

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if "(COMING SOON)" in feature["name"]:
            return
        item.pop("name", None)
        if feature.get("complex"):
            item["branch"] = feature["complex"]
        apply_category(Categories.ICE_CREAM, item)
        yield item
