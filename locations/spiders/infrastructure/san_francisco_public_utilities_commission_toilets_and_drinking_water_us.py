import json
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.hours import DAYS, DAYS_FULL, DAYS_WEEKDAY, OpeningHours
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class SanFranciscoPublicUtilitiesCommissionToiletsAndDrinkingWaterUSSpider(SocrataSpider):
    name = "san_francisco_public_utilities_commission_toilets_and_drinking_water_us"
    host = "data.sf.gov"
    resource_id = "wfq4-upmv"
    operators = {
        "library": ("San Francisco Public Library", "Q2901530"),
        "pit_stop": ("San Francisco Department of Public Works", "Q7413995"),
        "port": ("Port of San Francisco", "Q3398575"),
        "puc": ("San Francisco Public Utilities Commission", "Q7414097"),
        "rec": ("San Francisco Recreation & Park Department", "Q14683875"),
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["uid"]
        item["operator"], item["operator_wikidata"] = self.operators[feature["source"]]
        if feature.get("park") == "Camp Mather":
            # The city's camp near Yosemite, not in San Francisco.
            item["city"] = None
        match feature["resource_type"]:
            case "restroom":
                apply_category(Categories.TOILETS, item)
            case "drinking_water":
                apply_category(Categories.DRINKING_WATER, item)
                apply_yes_no("bottle", item, feature["bottle_filler"] == "1")
                apply_yes_no("dog", item, feature["dog_fountain"] == "1")
            case _:
                return

        item["opening_hours"] = OpeningHours()
        if (notes := feature.get("notes")) and notes.startswith("opening_hours = "):
            for day_hours in json.loads(notes.removeprefix("opening_hours = ")):
                day, hours = day_hours.split(":", 1)
                if day in DAYS_FULL:
                    item["opening_hours"].add_range(day, *hours.split("-"))
        elif feature.get("public_access_hours_open"):
            if days := {"Daily": DAYS, "Weekdays": DAYS_WEEKDAY}.get(feature["public_access_days"]):
                item["opening_hours"].add_days_range(
                    days,
                    feature["public_access_hours_open"],
                    feature["public_access_hours_close"],
                    time_format="%H:%M:%S",
                )
        yield item
