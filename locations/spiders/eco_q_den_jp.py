from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class EcoQDenJPSpider(Spider):
    name = "eco_q_den_jp"
    item_attributes = {"network": "エコQ電", "operator": "エネゲート", "operator_wikidata": "Q107412077"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://qden.enegate.jp/map/mapPinRepository.php",
            data={"mode": "getPins", "north": 46, "south": 24, "east": 154, "west": 122},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        # One row per charger, several rows per site
        locations = {charger["location_id"]: charger for charger in response.json()}
        for location_id, location in locations.items():
            yield JsonRequest(
                url="https://qden.enegate.jp/map/detailClass.php",
                data={"mode": "detailPage", "location_id": location_id},
                callback=self.parse_details,
                cb_kwargs={"location": location},
            )

    def parse_details(self, response: Response, location: dict) -> Any:
        yield JsonRequest(
            url="https://qden.enegate.jp/map/detailClass.php",
            data={"mode": "dayInfo", "location_id": location["location_id"]},
            callback=self.parse_hours,
            cb_kwargs={"location": location, "chargers": response.json()},
        )

    def parse_hours(self, response: Response, location: dict, chargers: list) -> Any:
        item = Feature()
        item["ref"] = location["location_id"]
        item["name"] = chargers[0]["name"]
        item["lat"] = location["latitude"]
        item["lon"] = location["longitude"]
        item["state"] = chargers[0]["state"]
        item["addr_full"] = chargers[0]["state"] + chargers[0]["city"] + chargers[0]["address"]
        item["extras"]["capacity"] = str(len(chargers))
        item["extras"]["charging_station:output"] = "{} kW".format(
            max(int(charger["max_electric_power"]) for charger in chargers)
        )

        item["opening_hours"] = OpeningHours()
        days = response.json()
        # The site treats the whole site as 24 hours from the first row, and days without a row as closed
        if days[0]["twentyfourseven"] == "1":
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
        else:
            for day in days:
                item["opening_hours"].add_range(
                    DAYS[int(day["day_of_week"]) - 1], day["period_begin"], day["period_end"]
                )
            item["opening_hours"].set_closed(
                [DAYS[i - 1] for i in range(1, 8) if str(i) not in [day["day_of_week"] for day in days]]
            )

        apply_category(Categories.CHARGING_STATION, item)
        yield item
