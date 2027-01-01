import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class GlsCZHRHUROSISKSpider(Spider):
    name = "gls_cz_hr_hu_ro_si_sk"
    GLS = {"brand": "GLS", "brand_wikidata": "Q366182"}
    start_urls = [
        f"https://map.gls-czech.com/data/deliveryPoints/{country}.json"
        for country in ["cz", "hr", "hu", "ro", "si", "sk"]
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["items"]:
            # Lockers of other networks that also accept GLS parcels: 2 is AlzaBox, 5 is DPD.
            if location.get("parcelLockerExternalProvider") in (2, 5):
                continue
            # Uninstalled lockers and test entries.
            if location.get("description") == "ODINSTALOVÁNO" or re.search(r"\btest\b", location["name"], re.I):
                continue
            if location["contact"]["address"].startswith("Testna adresa"):
                continue
            item = Feature()
            item["ref"] = location["id"]
            item["lat"], item["lon"] = location["location"]
            item["street_address"] = location["contact"]["address"]
            item["postcode"] = location["contact"]["postalCode"]
            item["city"] = location["contact"]["city"]
            item["country"] = location["contact"]["countryCode"]

            item["opening_hours"] = OpeningHours()
            for day, open_time, close_time, *lunch_break in location["hours"]:
                if lunch_break:
                    item["opening_hours"].add_range(DAYS[day - 1], open_time, lunch_break[0])
                    item["opening_hours"].add_range(DAYS[day - 1], lunch_break[1], close_time)
                else:
                    item["opening_hours"].add_range(DAYS[day - 1], open_time, close_time)

            apply_yes_no(Extras.WHEELCHAIR, item, location["hasWheelchairAccess"])
            if location["type"] == "parcel-locker":
                item.update(self.GLS)
                apply_category(Categories.PARCEL_LOCKER, item)
            else:
                item["name"] = location["name"]
                apply_category(Categories.GENERIC_POI, item)
                item["extras"]["post_office"] = "post_partner"
                item["extras"]["post_office:brand"] = self.GLS["brand"]
                item["extras"]["post_office:brand:wikidata"] = self.GLS["brand_wikidata"]
            yield item
