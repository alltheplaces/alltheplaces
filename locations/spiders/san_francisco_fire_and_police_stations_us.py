import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class SanFranciscoFireAndPoliceStationsUSSpider(SocrataSpider):
    name = "san_francisco_fire_and_police_stations_us"
    item_attributes = {"state": "CA"}
    host = "data.sf.gov"
    resource_id = "nc68-ngbr"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        name = feature["common_name"]
        if feature["department_name"] == "Fire Department":
            if not (m := re.fullmatch(r"Fire Station #(\d+)(?: - .+)?", name)):
                return
            item["name"] = f"Station {m.group(1)}"
            item["operator"], item["operator_wikidata"] = "San Francisco Fire Department", "Q7414030"
            apply_category(Categories.FIRE_STATION, item)
        elif feature["department_name"] == "Police Department":
            # Skips "Old Potrero Police Station" and the Park Patrol office.
            if not name.endswith("Station") or name.startswith(("Old ", "Park Patrol")):
                return
            item["name"] = name
            item["operator"], item["operator_wikidata"] = "San Francisco Police Department", "Q1320247"
            apply_category(Categories.POLICE, item)
        else:
            return
        item["ref"] = feature["facility_id"]
        item["street_address"] = item.pop("addr_full")
        yield item
