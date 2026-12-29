from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class CalgaryCityCouncilTrafficCamerasCASpider(SocrataSpider):
    name = "calgary_city_council_traffic_cameras_ca"
    item_attributes = {"operator": "Calgary City Council", "operator_wikidata": "Q4145705", "state": "AB"}
    host = "data.calgary.ca"
    resource_id = "k7p9-kppz"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["camera_url"]["description"].removeprefix("Camera ")
        item["name"] = feature["camera_location"]
        apply_category(Categories.SURVEILLANCE_CAMERA, item)
        item["extras"]["surveillance"] = "traffic"
        item["extras"]["contact:webcam"] = feature["camera_url"]["url"]
        yield item
