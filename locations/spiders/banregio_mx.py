import json
import re
from typing import Any, AsyncIterator
from urllib.parse import urlencode

from scrapy import Request, Spider
from scrapy.http import Response

from locations.brand_utils import extract_located_in
from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_ES, OpeningHours, day_range, sanitise_day


class BanregioMXSpider(Spider):
    name = "banregio_mx"
    item_attributes = {"brand": "Banregio", "brand_wikidata": "Q4853573"}
    no_refs = True

    STATES = (
        "Aguascalientes",
        "Baja California",
        "Baja California Sur",
        "Campeche",
        "Chiapas",
        "Chihuahua",
        "Ciudad de Mexico",
        "Coahuila",
        "Colima",
        "Durango",
        "Estado de Mexico",
        "Guanajuato",
        "Guerrero",
        "Hidalgo",
        "Jalisco",
        "Michoacan",
        "Morelos",
        "Nayarit",
        "Nuevo Leon",
        "Oaxaca",
        "Puebla",
        "Queretaro",
        "Quintana Roo",
        "San Luis Potosi",
        "Sinaloa",
        "Sonora",
        "Tabasco",
        "Tamaulipas",
        "Tlaxcala",
        "Veracruz",
        "Yucatan",
        "Zacatecas",
    )

    LOCATED_IN_MAPPINGS = [
        (["7 ELEVEN", "7-ELEVEN"], {"brand": "7-Eleven", "brand_wikidata": "Q259340"}),
        (["WALMART"], {"brand": "Walmart", "brand_wikidata": "Q483551"}),
        (["BODEGA AURRERA", "MI BODEGA"], {"brand": "Bodega Aurrera", "brand_wikidata": "Q3365858"}),
        (["HEB", "H-E-B"], {"brand": "H-E-B", "brand_wikidata": "Q830621"}),
        (["SORIANA"], {"brand": "Soriana", "brand_wikidata": "Q735562"}),
    ]

    async def start(self) -> AsyncIterator[Any]:
        for state in self.STATES:
            params = {
                "estado": state,
                "filtros": "Banregio,Cajeros,Cajero 360,Sucursal,SUCURSAL_EXCHANGE",
                "filtrosUrls": json.dumps(
                    {
                        "Cajero 360": "/api/atm/v1/branches-atms/atms",
                        "Banregio": "/api/atm/v1/branches-atms/branches",
                        "Sucursal": "/api/atm/v1/branches-atms/branches",
                        "SUCURSAL_EXCHANGE": "/api/atm/v1/branches-atms/branches",
                    }
                ),
            }
            url = (
                "https://www.banregio.com/content/anseris-api/"
                "mapa-sucursales-banregio.sucursales.json?" + urlencode(params)
            )
            yield Request(url)

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]:
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["located_in"], item["located_in_wikidata"] = extract_located_in(
                location["name"], self.LOCATED_IN_MAPPINGS, self
            )

            oh = OpeningHours()
            for start_day, end_day, open_time, close_time in re.findall(
                r"(\w+)(?: a (\w+))? de (\d+:\d\d) a (\d+:\d\d)",
                location["schedule"],
            ):
                start_day = sanitise_day(start_day, DAYS_ES)
                end_day = sanitise_day(end_day, DAYS_ES)
                if start_day and end_day:
                    for day in day_range(start_day, end_day):
                        oh.add_range(day, open_time, close_time)
                elif start_day:
                    oh.add_range(start_day, open_time, close_time)
            item["opening_hours"] = oh

            if location["type"] == "CAJERO":
                apply_category(Categories.ATM, item)
            else:
                apply_category(Categories.BANK, item)

            yield item
