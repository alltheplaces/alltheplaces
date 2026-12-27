from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser

FUELS = {
    "Diesel": Fuel.DIESEL,
    "GNV": Fuel.CNG,
    "GLP": Fuel.LPG,
}


class TerpelCOSpider(Spider):
    name = "terpel_co"
    item_attributes = {"brand": "Terpel", "brand_wikidata": "Q7703003"}
    start_urls = ["https://www.terpel.com/api/map_points/eds"]
    no_refs = True

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            item = DictParser.parse(location)
            item["street_address"] = location["dir"]
            item["city"] = location["ciu"]
            item["state"] = location["dep"]

            branch = location["nom"].removeprefix("EDS ").removeprefix("ESTACIÓN DE SERVICIO ")
            item["branch"] = (
                branch.removeprefix("ESTACION DE SERVICIO ").removeprefix("TERPEL ").removeprefix("Terpel ")
            )

            for product in location["price"]:
                if fuel := FUELS.get(product["productName"]):
                    apply_yes_no(fuel, item, True)

            services = [service["name"] for service in location["services"]]
            apply_yes_no(Extras.TOILETS, item, any("Baño" in service for service in services))
            apply_yes_no(Extras.ATM, item, "Cajero automático" in services)
            apply_yes_no(Extras.SHOWERS, item, "Duchas" in services)
            apply_yes_no(Extras.COMPRESSED_AIR, item, "Calibración de llantas" in services)

            apply_category(Categories.FUEL_STATION, item)
            yield item
