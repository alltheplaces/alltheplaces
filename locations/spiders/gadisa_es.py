import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class GadisaESSpider(Spider):
    name = "gadisa_es"
    start_urls = ["https://www.gadis.es/localizador", "https://www.claudio.es/localizador"]
    brands = {
        "www.gadis.es": {"brand": "Gadis", "brand_wikidata": "Q114398305"},
        "www.claudio.es": {"brand": "Claudio", "brand_wikidata": "Q123369953"},
    }

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        flight = "".join(
            json.loads(f'"{chunk}"')
            for chunk in re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', response.text)
        )
        centers, _ = json.JSONDecoder().raw_decode(flight, flight.index('"centerList":') + len('"centerList":'))
        for location in centers:
            if "coordenada" in location:
                lat, lon = location["coordenada"].split(",")[:2]
                item = Feature(
                    ref=location["id"],
                    street_address=location["dir"],
                    city=location["pob"],
                    state=location["prov"],
                    postcode=location["cp"],
                    phone=location["tel"],
                    lat=lat,
                    lon=lon,
                    branch=location["nombre"],
                )
                item["opening_hours"] = self.parse_hours(location["timetable"])
            else:
                lat, lon = location["coordinates"].split(",")
                item = Feature(
                    ref=location["id"],
                    street_address=location["address"],
                    city=location["town"],
                    state=location["prov"],
                    postcode=location["cp"],
                    phone=location["phone"],
                    lat=lat,
                    lon=lon,
                    branch=location["name"].removeprefix("CLAUDIO "),
                )
            item.update(self.brands[response.url.split("/")[2]])
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item

    @staticmethod
    def parse_hours(timetable: dict) -> OpeningHours:
        oh = OpeningHours()
        for days, value in [
            (DAYS[:5], timetable["semana"]),
            (["Sa"], timetable["sabado"]),
            (["Su"], timetable["domingo"]),
        ]:
            if value == "Cerrado":
                oh.set_closed(days)
                continue
            for interval in value.split(";"):
                open_time, close_time = interval.split("-")
                oh.add_days_range(days, open_time, close_time)
        return oh
