from collections import defaultdict
from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature

SOCKET_TYPES = {
    "CHAdeMO": "chademo",
    "Combo": "type1_combo",
    "J1772": "type1",
    "NACS": "nacs",
}


class FplEvolutionUSSpider(Spider):
    name = "fpl_evolution_us"
    item_attributes = {"brand": "FPL EVolution", "brand_wikidata": "Q138574160"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://apidmz.fpl.com/nee/evolution/v1/stations/status",
            headers={"apikey": "TUh1Wo3DTGRakg1UCHe19Mmk0hMcYEqC"},
        )

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        groups = defaultdict(list)
        for station in response.json():
            if station["sg_id"]:
                groups[station["sg_id"]].append(station)

        for sg_id, stations in groups.items():
            first = stations[0]
            item = Feature(
                ref=sg_id,
                branch=first["sg_name"],
                street_address=first["address"],
                city=first["city"],
                postcode=first["postal_code"],
                lat=first["sg_lat"],
                lon=first["sg_long"],
            )
            item["extras"]["capacity"] = str(sum(station["num_ports"] for station in stations))
            for socket in {token for station in stations for token in station["connector"].split(",")}:
                apply_yes_no(f"socket:{SOCKET_TYPES[socket]}", item, True)
            if all(station["restricted_flag"] for station in stations):
                item["extras"]["access"] = "private"
            apply_yes_no(
                Extras.FEE,
                item,
                any(station["energy_cost"] > 0 for station in stations),
                apply_positive_only=not all(station["energy_cost"] == 0 for station in stations),
            )
            apply_category(Categories.CHARGING_STATION, item)
            yield item
