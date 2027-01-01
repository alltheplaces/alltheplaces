from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.user_agents import BROWSER_DEFAULT


class CanacCASpider(JSONBlobSpider):
    name = "canac_ca"
    item_attributes = {"brand": "Canac", "brand_wikidata": "Q2935743"}
    start_urls = ["https://apisapcc.canac.ca/occ/v2/canac/stores?fields=FULL&pageSize=100&lang=en"]
    locations_key = "stores"
    needs_json_request = True
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("address"))

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = item.pop("name")
        item["branch"] = feature["displayName"]
        item["state"] = feature["region"]["isocodeShort"]

        oh = OpeningHours()
        oh.add_ranges_from_sap_dict(feature)
        item["opening_hours"] = oh

        apply_category(Categories.SHOP_HARDWARE, item)
        yield item
