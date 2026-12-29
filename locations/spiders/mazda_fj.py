from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.spiders.mazda_jp import MAZDA_SHARED_ATTRIBUTES


class MazdaFJSpider(Spider):
    name = "mazda_fj"
    item_attributes = MAZDA_SHARED_ATTRIBUTES
    start_urls = ["https://mazda.com.fj/umbraco/api/dealerapi/index"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for location in response.json():
            item = DictParser.parse(location)
            item["ref"] = f"{location['slug']}_{location['type']}"
            item["name"] = location["title"]
            item["street_address"] = merge_address_lines([location.get("addressOne"), location.get("addressTwo")])
            if phone := location.get("phone"):
                # Source lists multiple numbers; keep the first for valid phone parsing
                item["phone"] = phone.split(",", 1)[0].strip()
            item["email"] = location.get("email")
            item["lat"] = location.get("lat")
            item["lon"] = location.get("lng")

            # Prefer coordinates from Google Maps URL when the provided lat/lng look invalid for Fiji
            google_url = location.get("googleUrl", "")
            if "@" in google_url:
                try:
                    coords = google_url.split("@")[1].split(",")[:2]
                    lat, lon = float(coords[0]), float(coords[1])
                    if -20 < lat < -15 and 175 < lon < 180:
                        item["lat"] = lat
                        item["lon"] = lon
                except (IndexError, ValueError):
                    pass

            if hours := location.get("hours"):
                oh = OpeningHours()
                oh.add_ranges_from_string(hours.replace("<br/>", " ").replace("to", "-"))
                item["opening_hours"] = oh

            if location["type"] == "Sales":
                apply_category(Categories.SHOP_CAR, item)
            elif location["type"] == "Parts":
                apply_category(Categories.SHOP_CAR_PARTS, item)
            elif location["type"] == "Service":
                apply_category(Categories.SHOP_CAR_REPAIR, item)
            else:
                continue

            yield item
