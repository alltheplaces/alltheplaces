from typing import Any, AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

SOCKET_TYPES = {
    "CCS1": "type1_combo",
    "CHAdeMO": "chademo",
    "Tesla": "nacs",
    "Type 1(J-1772)": "type1",
}

PINS_URL = "https://web2.evcs.com/ajx/locations-pins.php"
PIN_URL = "https://web2.evcs.com/ajx/location-pin.php?id={}"


class EvcsUSSpider(Spider):
    name = "evcs_us"
    item_attributes = {"operator": "EVCS", "operator_wikidata": "Q117302781"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request(PINS_URL, callback=self.parse)

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        for pin in response.json():
            if pin["comingsoon"]:
                continue
            yield Request(PIN_URL.format(pin["id"]), callback=self.parse_pin)

    def parse_pin(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        pin = response.json()
        details = pin["details"]
        address = details["address"]
        item = Feature(
            {
                "ref": str(pin["id"]),
                "branch": details["name"],
                "street_address": address["street_address"],
                "city": address["city"],
                "state": address["state"],
                "postcode": address["zip_code"],
                "lat": pin["lat"],
                "lon": pin["lng"],
            }
        )
        counts: dict[str, int] = {}
        outputs: dict[str, float] = {}
        for station in details["stations"]:
            for outlet in station["outlets"]:
                socket = SOCKET_TYPES.get(outlet["type"])
                if socket is None:
                    continue
                counts[socket] = counts.get(socket, 0) + outlet["count"]
                outputs[socket] = max(outputs.get(socket, 0), float(station["kw"]))
        item["extras"] = {f"socket:{socket}": str(count) for socket, count in counts.items()}
        item["extras"].update({f"socket:{socket}:output": f"{output:g} kW" for socket, output in outputs.items()})
        if counts:
            item["extras"]["capacity"] = str(sum(counts.values()))
        apply_category(Categories.CHARGING_STATION, item)
        yield item
