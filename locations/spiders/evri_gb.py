import math
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import country_iseadgg_centroids, vincenty_distance
from locations.hours import OpeningHours


class EvriGBSpider(Spider):
    name = "evri_gb"
    EVRI = {"brand": "Evri", "brand_wikidata": "Q115200168"}
    custom_settings = {"DEFAULT_REQUEST_HEADERS": {"apiKey": "Aqf8GdiU1xzx1tIXEYTp38fLtkVdrnGB"}}

    # The API returns at most 50 points within at most 50 km. A saturated
    # search is covered again with 7 circles of half the radius (centre plus
    # 6 around it at sqrt(3)/2 of the radius), which fully cover it.
    MAX_POINTS = 50

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, lon in country_iseadgg_centroids("GB", 48):
            yield self.make_request(lat, lon, 50)

    def make_request(self, lat: float, lon: float, radius_km: float) -> JsonRequest:
        return JsonRequest(
            f"https://api.hermesworld.co.uk/enterprise-parcelshop-api/v1/parcelshop?latitude={lat:.5f}&longitude={lon:.5f}&distance={radius_km:.3f}&count={self.MAX_POINTS}",
            meta={"lat": lat, "lon": lon, "radius_km": radius_km},
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        # No points in range is a 204 with an empty body.
        if response.status == 204:
            return
        locations = response.json()
        for location in locations:
            # Searches near the coast also return partner points in France.
            if location["address"]["countryCode"] != "GB":
                continue
            # InPost lockers (LBOX) are collected by inpost_gb.
            if location["nodeType"] == "LBOX":
                continue
            item = DictParser.parse(location)
            item["ref"] = location["parcelShopId"]
            item["street_address"] = location["address"]["line1"]
            item["city"] = location["address"]["line2"]

            item["opening_hours"] = OpeningHours()
            for rule in location["businessHours"]:
                item["opening_hours"].add_range(rule["dayOfWeek"], rule["openTime"], rule["closeTime"])

            if location["nodeType"] == "QBOX":
                item.update(self.EVRI)
                item.pop("name")
                apply_category(Categories.PARCEL_LOCKER, item)
            else:
                item["name"] = location["description"]
                apply_category(Categories.GENERIC_POI, item)
                item["extras"]["post_office"] = "post_partner"
                item["extras"]["post_office:brand"] = self.EVRI["brand"]
                item["extras"]["post_office:brand:wikidata"] = self.EVRI["brand_wikidata"]
            yield item

        radius_km = response.meta["radius_km"]
        if len(locations) < self.MAX_POINTS:
            return
        covered_km = max(location["distance"] for location in locations)
        lat, lon = response.meta["lat"], response.meta["lon"]
        while covered_km < radius_km:
            for bearing in range(0, 360, 60):
                child_lat, child_lon = vincenty_distance(lat, lon, radius_km * math.sqrt(3) / 2, bearing)
                yield self.make_request(child_lat, child_lon, radius_km / 2)
            radius_km /= 2
