import json
import re

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.json_blob_spider import JSONBlobSpider


class VenipakSpider(JSONBlobSpider):
    name = "venipak"
    start_urls = ["https://go.venipak.lt/ws/get_pickup_points"]

    def post_process_item(self, item, response, location):
        # "Venipak locker, Vilniaus MAXIMA Venipak paštomatas" or "Venipak Pickup, DROGAS"
        host = location["name"].split(", ", 1)[1]
        item["street_address"] = item.pop("addr_full")
        if location["type"] == 3:
            apply_category(Categories.PARCEL_LOCKER, item)
            if "udrop" in host.lower():
                # Shared locker network used by several couriers
                item["name"] = "uDrop"
            else:
                item["name"] = item["brand"] = "Venipak"
                item["brand_wikidata"] = "Q124379827"
            item["branch"] = re.sub(
                r"\s+",
                " ",
                re.sub(
                    r"(?i)\b(venipak|udrop|paštomatas|pakiautomaat|pakomāts|pakomats)\b", "", location["display_name"]
                ),
            ).strip()
        else:
            apply_category(Categories.GENERIC_POI, item)
            item["name"] = host
            item["phone"] = location["contact_t"]
            item["extras"]["post_office"] = "post_partner"
            item["extras"]["post_office:brand"] = "Venipak"

        rules = json.loads(location["working_hours"])
        # Some points have "00:00" to "00:00" on every day, unclear if open all day or closed
        if rules and not all(rule["openTime"] == rule["closeTime"] for rule in rules):
            item["opening_hours"] = OpeningHours()
            for rule in rules:
                item["opening_hours"].add_range(DAYS[rule["dayOfWeek"] - 1], rule["openTime"], rule["closeTime"])
            for day in DAYS:
                if day not in item["opening_hours"].day_hours:
                    item["opening_hours"].set_closed(day)

        yield item
