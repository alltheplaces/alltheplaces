import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.dict_parser import DictParser

SOCKET_TYPE_MAP = {
    "Type 2": "type2",
    "CCS": "type2_combo",
}


class BelievGBSpider(Spider):
    name = "believ_gb"
    item_attributes = {"brand": "Believ", "brand_wikidata": "Q129085075"}
    start_urls = ["https://charge.believ.com/map"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        # Search for the desired JavaScript file to collect action token
        yield response.follow(
            url=response.xpath('//script[contains(@src, "static/chunks/app/map/layout-")]/@src').get(),
            callback=self.parse_action_token,
        )

    def parse_action_token(self, response: Response, **kwargs: Any) -> Any:
        # Extract the current Next.js Server Action token for getLocations.
        # Fall back to the last known token if extraction fails.
        action_token = "4069464a23bd983bb214b7d0b906bc0071bf42658e"
        if match := re.search(
            r'\("([a-f0-9]+)",\w\.callServer,void 0,\w\.findSourceMapURL,"getLocations"\)',
            response.text,
        ):
            action_token = match.group(1)

        yield JsonRequest(
            url="https://charge.believ.com/map",
            data=[
                {"charging_speed_ids": [], "origin_lat": 51.5074, "origin_lng": -0.1278, "radius": 20000, "limit": 5000}
            ],
            headers={"next-action": action_token},
            callback=self.parse_stations,
        )

    def parse_stations(self, response: Response, **kwargs: Any) -> Any:
        for line in response.text.splitlines():
            if not line.startswith("1:"):
                continue

            for station in json.loads(line[2:])["result"]["items"]:
                item = DictParser.parse(station)
                item["branch"] = item.pop("name", None)

                if not item.get("addr_full"):
                    item["addr_full"] = station.get("formatted_address")

                if station.get("gmaps_lat") and station.get("gmaps_lng"):
                    item["lat"] = station["gmaps_lat"]
                    item["lon"] = station["gmaps_lng"]

                station_overview = station.get("connectors_overview") or {}
                if capacity := station_overview.get("count"):
                    item["extras"]["capacity"] = str(capacity)

                for socket in station_overview.get("connectors_overviews_by_plug_type", []):
                    plug_type = socket.get("plug_type")
                    if plug_type in SOCKET_TYPE_MAP:
                        socket_type = SOCKET_TYPE_MAP[plug_type]
                    else:
                        self.crawler.stats.inc_value(f"atp/{self.name}/unhandled_socket_type/{plug_type}")
                        socket_type = "unknown"

                    apply_yes_no(f"socket:{socket_type}", item, True)

                    if socket_count := socket.get("count"):
                        item["extras"][f"socket:{socket_type}"] = str(socket_count)

                    if max_power := socket.get("max_power"):
                        item["extras"][f"{socket_type}:output"] = f"{max_power} kW"

                apply_category(Categories.CHARGING_STATION, item)
                yield item
