import json
import re

from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import set_planned
from locations.pipelines.address_clean_up import clean_address

DAY_KEYS = {
    "Mo": "monday",
    "Tu": "tuesday",
    "We": "wednesday",
    "Th": "thursday",
    "Fr": "friday",
    "Sa": "sat",
    "Su": "sun",
}


class BiggbyCoffeeUSSpider(Spider):
    name = "biggby_coffee_us"
    item_attributes = {"brand": "Biggby Coffee", "brand_wikidata": "Q4906876"}
    start_urls = ["https://biggby.com/locations/"]

    def parse(self, response):
        data = json.loads(
            re.search(
                r"locations:\s*(\[.*\])\s*}", response.xpath('//*[contains(text(),"feedbackForm")]//text()').get()
            ).group(1)
        )
        for location in data:
            location = location["meta"]
            if location["store_display_location"] == "hide":
                continue
            item = DictParser.parse(location)
            if location["store_coming_soon"]:
                set_planned(item)
            apply_yes_no(Extras.WIFI, item, location["wifi"])
            apply_yes_no(Extras.DRIVE_THROUGH, item, location["drive_thru"])
            item["ref"] = location.get("store_id")
            item["street_address"] = clean_address([location.get("address_one"), location.get("address_two")])
            if location_map := location.get("location_map"):
                item["addr_full"] = location_map.get("address")
                if location_map.get("lat") and location_map.get("lng"):
                    item["lat"] = location_map["lat"]
                    item["lon"] = location_map["lng"]
            item["opening_hours"] = self.parse_hours(location)
            apply_category(Categories.CAFE, item)
            yield item

    def parse_hours(self, meta: dict) -> OpeningHours:
        oh = OpeningHours()
        try:
            for day_abbrev, day_key in DAY_KEYS.items():
                open_hour = meta.get(f"{day_key}_open_hour")
                close_hour = meta.get(f"{day_key}_close_hour")
                if open_hour and close_hour:
                    oh.add_range(day_abbrev, open_hour, close_hour, time_format="%H%M")
        except Exception:
            pass
        return oh
