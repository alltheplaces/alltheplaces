import re

from scrapy import Spider
from w3lib.html import remove_tags, remove_tags_with_content

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours

BRAND_MAPPING = {
    "Ipiranga": {"brand": "Ipiranga", "brand_wikidata": "Q2081136"},
    "Shell": {"brand": "Shell", "brand_wikidata": "Q110716465"},
    "SIM": {"brand": "SIM", "brand_wikidata": "Q132146636"},
    "BR": {"brand": "BR", "brand_wikidata": "Q4836468"},
}


class SimBRSpider(Spider):
    name = "sim_br"

    start_urls = ["https://www.simrede.com.br/unidades"]

    def parse(self, response):
        # The feed repeats stations, often omitting coordinates on later copies.
        stations = {}
        for station in response.json():
            key = (station["slug"], station["logradouro"], station["cidade"], station["uf"])
            if key not in stations or not stations[key]["latitude"]:
                stations[key] = station

        for station in stations.values():
            lat = station.pop("latitude")
            lon = station.pop("longitude")
            item = DictParser.parse(station)
            if lat and lon:
                try:
                    lat, lon = float(lat.rstrip(",")), float(lon.rstrip(","))
                except ValueError:
                    pass
                else:
                    # Some pairs are reversed or point outside Brazil.
                    if -35 <= lat <= 6 and -75 <= lon <= -32:
                        item["lat"], item["lon"] = lat, lon
                    elif -35 <= lon <= 6 and -75 <= lat <= -32:
                        item["lat"], item["lon"] = lon, lat
            item["city"] = station.get("cidade")
            item["state"] = station.get("estado")
            item["street_address"] = station.get("logradouro")
            item["phone"] = station.get("contato")

            if station.get("bandeira") in BRAND_MAPPING:
                item["brand"] = BRAND_MAPPING[station.get("bandeira")]["brand"]
                item["brand_wikidata"] = BRAND_MAPPING[station.get("bandeira")]["brand_wikidata"]
            else:
                item["brand"] = station.get("bandeira")

            hours = remove_tags_with_content(station.get("horario_funcionamento") or "", which_ones=("style",))
            hours = remove_tags(hours).strip().lower().removeprefix("atendimento ").strip()
            item["opening_hours"] = OpeningHours()
            if hours in ("24h", "24 horas"):
                item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
            elif match := re.fullmatch(r"(\d{1,2}h|\d{1,2}:\d{2}) [àá]s (\d{1,2}h|\d{1,2}:\d{2})", hours):
                item["opening_hours"].add_days_range(DAYS, *match.groups(), time_format=["%Hh", "%H:%M"])

            apply_category(Categories.FUEL_STATION, item)
            yield item
