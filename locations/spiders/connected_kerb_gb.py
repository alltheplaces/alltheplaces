from typing import Iterable

from locations.categories import Categories, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.yext_answers import YextAnswersSpider

SOCKET_TYPES = {
    "CHADEMO": "chademo",
    "Type 2_COMBO": "type2_combo",
    "Type 2": "type2",
}


class ConnectedKerbGBSpider(YextAnswersSpider):
    name = "connected_kerb_gb"
    item_attributes = {
        "operator": "Connected Kerb",
        "operator_wikidata": "Q113579669",
    }
    experience_key = "connected-kerb-experience"
    api_key = "65286a7c2d3f8906c12223f866ff2eea"
    locale = "en_GB"
    drop_attributes = {"facebook", "twitter"}

    def parse_item(self, location: dict, item: Feature) -> Iterable[Feature]:
        apply_category(Categories.CHARGING_STATION, item)
        yield item

        for point in location.get("c_connectorData", []):
            yield from self.parse_charging_point(point, item)

    def parse_charging_point(self, point: dict, parent: Feature) -> Iterable[Feature]:
        item = Feature(
            city=parent.get("city"),
            country=parent.get("country"),
            lat=parent.get("lat"),
            lon=parent.get("lon"),
            opening_hours=parent.get("opening_hours"),
            postcode=parent.get("postcode"),
            state=parent.get("state"),
            street_address=parent.get("street_address"),
        )
        item["ref"] = f'{parent["ref"]}-{point["id"]}'

        apply_category(Categories.CHARGE_POINT, item)

        socket_type = point["standard"]
        if socket_type in SOCKET_TYPES:
            socket_type = SOCKET_TYPES[socket_type]
        else:
            self.crawler.stats.inc_value(f"atp/{self.name}/unhandled_socket_type/{socket_type}")
            socket_type = "unknown"

        apply_yes_no(f"socket:{socket_type}", item, True)
        item["extras"][f"socket:{socket_type}:voltage"] = point["voltage"]
        item["extras"][f"socket:{socket_type}:current"] = point["amperage"]

        yield item
