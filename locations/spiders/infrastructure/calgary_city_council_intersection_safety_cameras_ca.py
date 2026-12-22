from typing import Iterable

from scrapy.http import Response

from locations.categories import apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class CalgaryCityCouncilIntersectionSafetyCamerasCASpider(SocrataSpider):
    name = "calgary_city_council_intersection_safety_cameras_ca"
    item_attributes = {"operator": "Calgary City Council", "operator_wikidata": "Q4145705", "state": "AB"}
    host = "data.calgary.ca"
    resource_id = "dv2f-necx"
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["name"] = feature["description"].split("Direction", 1)[0]
        # The cameras detect both speeding and red light running.
        apply_category({"highway": "speed_camera", "enforcement": "maxspeed;traffic_signals"}, item)
        yield item
