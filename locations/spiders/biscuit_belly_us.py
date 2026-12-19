from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BiscuitBellyUSSpider(JSONBlobSpider):
    name = "biscuit_belly_us"
    item_attributes = {"brand": "Biscuit Belly"}
    allowed_domains = ["biscuitbelly.com"]
    start_urls = ["https://biscuitbelly.com/api/ordering-api/v1/locations"]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    locations_key = "data"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["street_address"] = item.pop("addr_full")
        item["website"] = f'https://biscuitbelly.com/locations/{feature["slug"]}'
        apply_yes_no(Extras.TAKEAWAY, item, feature.get("supportsPickup"))
        apply_yes_no(Extras.DELIVERY, item, feature.get("supportsDelivery"))
        apply_yes_no(Extras.DRIVE_THROUGH, item, feature.get("supportsDriveThru"))
        apply_yes_no(Extras.INDOOR_SEATING, item, feature.get("supportsDineIn"))
        apply_category(Categories.RESTAURANT, item)
        yield item
