import json
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class DoorsPlusAUSpider(JSONBlobSpider):
    name = "doors_plus_au"
    item_attributes = {"name": "Doors Plus", "brand": "Doors Plus", "brand_wikidata": "Q78945358"}
    start_urls = ["https://www.doorsplus.com.au/pages/store-locator"]
    name_is_branch = True

    def extract_json(self, response: Response) -> list[dict]:
        return json.loads(response.xpath('//script[@id="dp-showroom-data"]/text()').get())

    def pre_process_data(self, feature: dict) -> None:
        # "region" is a showroom group name, not a state
        feature.pop("region")
        feature.pop("addressLine")
        feature["street_address"] = feature.pop("address")

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["website"] = response.urljoin(feature["url"])
        item["opening_hours"] = OpeningHours()
        for rule in feature["hours"]:
            if rule["closed"]:
                item["opening_hours"].set_closed(rule["day"])
            else:
                item["opening_hours"].add_range(rule["day"], rule["open"], rule["close"])
        apply_category(Categories.SHOP_DOORS, item)
        yield item
