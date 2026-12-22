from typing import Iterable

from scrapy.http import Response

from locations.categories import apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilIntersectionSafetyCamerasCASpider(SocrataSpider):
    name = "edmonton_city_council_intersection_safety_cameras_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "7fnd-72gr"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["site_id"]
        item["name"] = "{} {}".format(feature["approach"], feature["cross_street"])
        # The devices detect both speeding and red light running.
        apply_category({"highway": "speed_camera", "enforcement": "maxspeed;traffic_signals"}, item)
        item["extras"]["maxspeed"] = feature["posted_speed"].removesuffix(" km/h")
        item["extras"]["start_date"] = feature["activation_date"].split("T", 1)[0]
        yield item
