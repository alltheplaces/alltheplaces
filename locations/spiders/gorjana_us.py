import json
import re
from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class GorjanaUSSpider(JSONBlobSpider):
    name = "gorjana_us"
    item_attributes = {"brand": "Gorjana", "brand_wikidata": "Q115200885"}
    start_urls = ["https://www.gorjana.com/pages/store-locator"]
    name_is_branch = True

    def extract_json(self, response: TextResponse) -> list[dict]:
        self.fallback_coords = {}
        for store in self.extract_array(response, "storeLocations"):
            if store.get("yextId"):
                self.fallback_coords[store["yextId"]] = store["address"]
        return self.extract_array(response, "yextStoreLocations")

    @staticmethod
    def extract_array(response: TextResponse, key: str) -> list[dict]:
        match = re.search(rf"{key}:\s*", response.text)
        locations, _ = json.JSONDecoder().raw_decode(response.text[match.end() :])
        return locations

    def pre_process_data(self, feature: dict) -> None:
        feature["id"] = feature["$key"]["primary_key"]
        feature["name"] = feature.pop("c_gorjanaStoreName")
        feature["website"] = feature["websiteUrl"]["url"]
        if "yextDisplayCoordinate" not in feature and feature["id"] in self.fallback_coords:
            address = self.fallback_coords[feature["id"]]
            feature["yextDisplayCoordinate"] = {
                "latitude": address["latitude"],
                "longitude": address["longitude"],
            }

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_JEWELRY, item)

        item["extras"]["ref:google:place_id"] = location["googlePlaceId"]

        oh = OpeningHours()
        for day_name, day in location["hours"].items():
            if day_name == "holidayHours":
                continue
            if day.get("isClosed"):
                oh.set_closed(day_name.title())
                continue
            for interval in day.get("openIntervals", []):
                oh.add_range(day_name.title(), interval["start"], interval["end"])
        item["opening_hours"] = oh

        yield item
