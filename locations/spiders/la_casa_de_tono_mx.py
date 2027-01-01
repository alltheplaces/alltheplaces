import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_ES, OpeningHours
from locations.items import Feature

STATES = {"cdmx": "Ciudad de México", "estado-de-mexico": "Estado de México"}


class LaCasaDeTonoMXSpider(Spider):
    name = "la_casa_de_tono_mx"
    item_attributes = {"brand": "La Casa de Toño", "brand_wikidata": "Q125259119"}
    start_urls = ["https://sucursales.lacasadetono.mx/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = json.loads(re.search(r"const sucursales = (\[.*?\]);", response.text, re.S).group(1))
        for store in stores:
            item = Feature()
            item["ref"] = store["slug"]
            item["branch"] = store["nombre"]
            item["lat"] = store["lat"]
            item["lon"] = store["lng"]
            item["website"] = response.urljoin(store["url"])

            address = store["direccion"].split(", ")
            item["street_address"] = ", ".join(address[:-3])
            item["city"] = store["delegacion"]
            item["state"] = STATES[store["url"].split("/")[1]]
            item["postcode"] = address[-2].removeprefix("C.P. ")

            item["opening_hours"] = OpeningHours()
            for rule in store["horario"].split(" / "):
                match = re.match(r"(\d+:\d+) a (\d+:\d+)(?: \((.+)\))?$", rule)
                if match.group(3) and "-" in match.group(3):
                    first, last = match.group(3).split("-")
                    days = DAYS[DAYS.index(DAYS_ES[first]) : DAYS.index(DAYS_ES[last]) + 1]
                elif match.group(3):
                    days = [DAYS_ES[match.group(3)]]
                else:
                    days = DAYS
                item["opening_hours"].add_days_range(days, match.group(1), match.group(2))

            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "mexican"
            yield item
