from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

# Networks whose stations are already covered by a dedicated spider
EXCLUDED_NETWORKS = {
    "Blink Network",  # blink
    "ChargePoint Network",  # chargepoint
    "Electrify America",  # electrify_america_us
    "FLO",  # flo_ca_us
    "IONNA",  # ionna_us
    "RED_E",  # red_e
    "RIVIAN_ADVENTURE",  # rivian_us
    "RIVIAN_WAYPOINTS",  # rivian_us
    "SHELL_RECHARGE",  # shell_recharge
    "eVgo Network",  # evgo_us
}

NETWORK_BRANDS = {
    "7CHARGE": {"brand": "7-Eleven", "brand_wikidata": "Q259340"},
    "ABM": {"brand": "ABM", "brand_wikidata": "Q4650338"},
    "APPLEGREEN": {"brand": "Applegreen Electric", "brand_wikidata": "Q7178908"},
    "BP_PULSE": {"brand": "bp pulse", "brand_wikidata": "Q39057719"},
    "CHARGELAB": {"brand": "ChargeLab", "brand_wikidata": "Q128770776"},
    "CHARGESMART_EV": {"brand": "ChargeSmart", "brand_wikidata": "Q140026497"},
    "CIRCLE_K": {"brand": "Circle K", "brand_wikidata": "Q3268010"},
    "EV Connect": {"brand": "EV Connect", "brand_wikidata": "Q126652985"},
    "EVCS": {"brand": "EVCS", "brand_wikidata": "Q117302781"},
    "EVGATEWAY": {"brand": "EvGateway", "brand_wikidata": "Q127869937"},
    "FCN": {"brand": "Francis Energy", "brand_wikidata": "Q123565578"},
    "FORD_CHARGE": {"brand": "Ford", "brand_wikidata": "Q44294"},
    "FPLEV": {"brand": "FPL EVolution", "brand_wikidata": "Q138574160"},
    "GRAVITI_ENERGY": {"brand": "Graviti Energy", "brand_wikidata": "Q134591515"},
    "KWIK_CHARGE": {"brand": "Kwik Trip", "brand_wikidata": "Q6450420"},
    "LOOP": {"brand": "Loop", "brand_wikidata": "Q135741953"},
    "MERCEDES_BENZ": {"brand": "Mercedes-Benz", "brand_wikidata": "Q36008"},
    "NAYAX_ENERGY": {"brand": "Nayax", "brand_wikidata": "Q39052983"},
    "OpConnect": {"brand": "opconnect", "brand_wikidata": "Q127700932"},
    "SWTCH": {"brand": "SWTCH", "brand_wikidata": "Q127502151"},
    "Tesla": {"brand": "Tesla Supercharger", "brand_wikidata": "Q17089620"},
    "Tesla Destination": {"brand": "Tesla", "brand_wikidata": "Q478214"},
    "WALMART": {"brand": "Walmart", "brand_wikidata": "Q483551"},
}

SOCKET_TYPES = {
    "CHADEMO": "chademo",
    "J1772": "type1",
    "J1772COMBO": "type1_combo",
    "J3271": "nacs",
    "TESLA": "nacs",
}


class AfdcUSSpider(Spider):
    name = "afdc_us"
    allowed_domains = ["developer.nlr.gov"]
    start_urls = [
        "https://developer.nlr.gov/api/alt-fuel-stations/v1.json?api_key=DEMO_KEY&fuel_type=ELEC&ev_charging_level=dc_fast&status=E&access=public&country=US&limit=all",
        "https://developer.nlr.gov/api/alt-fuel-stations/v1.json?api_key=DEMO_KEY&fuel_type=ELEC&ev_charging_level=2&status=E&access=public&country=US&limit=all",
    ]
    custom_settings = {"DOWNLOAD_TIMEOUT": 120}

    def parse(self, response: Response, **kwargs) -> Iterable[Feature]:
        for station in response.json()["fuel_stations"]:
            network = station["ev_network"]
            if network in EXCLUDED_NETWORKS:
                continue
            if "ev_charging_level=2" in response.url and (station["ev_dc_fast_num"] or 0) > 0:
                continue  # Already emitted from the DC fast response, with all of its units
            if station["latitude"] is None and station["longitude"] is None:
                continue

            item = Feature()
            item["ref"] = str(station["id"])
            item["name"] = station["station_name"]
            item["lat"] = station["latitude"]
            item["lon"] = station["longitude"]
            item["street_address"] = station["street_address"]
            item["city"] = station["city"]
            item["state"] = station["state"]
            if postcode := station["zip"]:
                item["postcode"] = postcode
            # Branded networks stamp one generic hotline on every station; only
            # brandless stations publish a number of their own
            if network == "Non-Networked" and (phone := station["station_phone"]) and phone != "NA":
                item["phone"] = phone
            if (station["access_days_time"] or "").strip().lower().startswith("24 hours daily"):
                item["opening_hours"] = "24/7"

            if brand := NETWORK_BRANDS.get(network):
                item.update(brand)
            elif network != "Non-Networked":
                item["brand"] = network

            self.parse_sockets(station, item)
            apply_category(Categories.CHARGING_STATION, item)
            yield item

    def parse_sockets(self, station: dict, item: Feature) -> None:
        counts = {}
        outputs = {}
        for unit in station["ev_charging_units"] or []:
            for connector_type, connector in unit["connectors"].items():
                if (socket_type := SOCKET_TYPES.get(connector_type)) and connector["port_count"]:
                    counts[socket_type] = counts.get(socket_type, 0) + connector["port_count"]
                    if connector["power_kw"]:
                        outputs[socket_type] = max(outputs.get(socket_type, 0), connector["power_kw"])
        if not station["ev_charging_units"] and len(station["ev_connector_types"] or []) == 1:
            if (socket_type := SOCKET_TYPES.get(station["ev_connector_types"][0])) and (
                total := sum(
                    station[key] or 0 for key in ("ev_dc_fast_num", "ev_level1_evse_num", "ev_level2_evse_num")
                )
            ):
                counts[socket_type] = total
        for socket_type, count in counts.items():
            item["extras"][f"socket:{socket_type}"] = str(count)
            if output := outputs.get(socket_type):
                item["extras"][f"socket:{socket_type}:output"] = f"{output:g}"
