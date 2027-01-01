import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class GreatEasternTradingINSpider(JSONBlobSpider):
    name = "great_eastern_trading_in"
    item_attributes = {
        "name": "Great Eastern Trading",
        "brand": "Great Eastern Trading",
        "brand_wikidata": "Q142449854",
    }
    start_urls = [
        "https://firestore.googleapis.com/v1/projects/greateasterntradingco/databases/(default)/documents/branches?pageSize=300"
    ]
    locations_key = "documents"

    def pre_process_data(self, feature: dict) -> None:
        fields = feature["fields"]
        location = fields["location"]["mapValue"]["fields"]
        images = fields["outsideImages"]["arrayValue"]["values"]
        ref = feature["name"].rsplit("/", 1)[-1]
        feature.clear()
        feature.update(
            {
                "id": ref,
                "name": fields["storeName"]["stringValue"],
                "lat": location["lat"]["doubleValue"],
                "lon": location["long"]["doubleValue"],
                "phone": fields["storePhone"]["stringValue"],
                "email": fields["storeEmail"]["stringValue"],
                "image": images[0]["stringValue"],
            }
        )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["branch"] = re.sub(r"(?i)^great eastern trading co\.?\s+", "", item.pop("name"))
        item["image"] = feature["image"]
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item
