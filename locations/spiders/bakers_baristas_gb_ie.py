from typing import Iterable

from scrapy.http import Response

from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.user_agents import BROWSER_DEFAULT


class BakersBaristasGBIESpider(JSONBlobSpider):
    name = "bakers_baristas_gb_ie"
    item_attributes = {
        "brand_wikidata": "Q85199581",
        "brand": "Bakers + Baristas",
    }
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    start_urls = ["https://matthews42.sg-host.com/test-location-app/store-locations.php"]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").replace("Bakers + Baristas - ", "")
        item["phone"] = feature["address"].get("phone")
        if hours := feature.get("opening_hours"):
            item["opening_hours"] = OpeningHours()
            for period in hours["regularHours"]["periods"]:
                item["opening_hours"].add_range(period["openDay"].title(), period["openTime"], period["closeTime"])
        yield item
