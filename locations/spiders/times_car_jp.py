import math
from typing import Any, AsyncIterator, Iterable

from pyproj import Transformer
from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.geo import KILOMETERS_PER_DEGREE_LATITUDE, country_iseadgg_centroids
from locations.items import Feature

# Tokyo (EPSG:4301) -> WGS 84 (EPSG:4326) via EPSG:15484 (Tokyo to WGS 84 (108)).
TOKYO_TO_WGS84 = Transformer.from_pipeline("EPSG:15484")


class TimesCarJPSpider(Spider):
    name = "times_car_jp"
    item_attributes = {
        "brand": "タイムズカー",
        "brand_wikidata": "Q17987881",
        "operator": "タイムズモビリティ",
        "operator_wikidata": "Q115248773",
    }
    requires_proxy = True  # Akamai blocks datacentre IPs
    custom_settings = {"ROBOTSTXT_OBEY": False}  # robots.txt disallows the teeda.ajax endpoint

    # The map endpoint only returns a limited number of stations per bounding
    # box, so boxes that hit the limit are subdivided and re-queried.
    MAX_RESULTS = 50
    SEARCH_RADIUS_KM = 48
    MIN_HALF_SIDE_KM = 1

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, lon in country_iseadgg_centroids("JP", self.SEARCH_RADIUS_KM):
            # The API searches in the Tokyo datum.
            lat, lon = TOKYO_TO_WGS84.transform(lat, lon, direction="INVERSE")
            yield self.make_request(lat, lon, self.SEARCH_RADIUS_KM)

    def make_request(self, lat: float, lon: float, half_side_km: float) -> JsonRequest:
        lat_delta = half_side_km / KILOMETERS_PER_DEGREE_LATITUDE
        lon_delta = half_side_km / (KILOMETERS_PER_DEGREE_LATITUDE * math.cos(math.radians(lat)))
        return JsonRequest(
            "https://share.timescar.jp/view/station/teeda.ajax?component=station_stationMapPage&action=ajaxViewMap"
            f"&minlat={lat - lat_delta:.6f}&maxlat={lat + lat_delta:.6f}"
            f"&minlon={lon - lon_delta:.6f}&maxlon={lon + lon_delta:.6f}",
            cb_kwargs={"lat": lat, "lon": lon, "half_side_km": half_side_km},
        )

    def parse(self, response: Response, lat: float, lon: float, half_side_km: float) -> Iterable[Any]:
        locations = response.json()
        if isinstance(locations, dict):
            # ajaxViewMap wraps the station list in an "s" key, per the site's stationMap.js.
            locations = locations["s"]
        if len(locations) >= self.MAX_RESULTS:
            if half_side_km <= self.MIN_HALF_SIDE_KM:
                self.logger.warning(f"Results may be truncated at {lat}, {lon}")
            else:
                # Subdivide the box into 4 and re-query; the children cover it.
                child_half_side = half_side_km / 2
                lat_child = child_half_side / KILOMETERS_PER_DEGREE_LATITUDE
                lon_child = child_half_side / (KILOMETERS_PER_DEGREE_LATITUDE * math.cos(math.radians(lat)))
                for dy in (lat_child, -lat_child):
                    for dx in (lon_child, -lon_child):
                        yield self.make_request(lat + dy, lon + dx, child_half_side)
                return

        for location in locations:
            item = Feature()
            item["ref"] = location["cd"]
            item["branch"] = location["nm"]
            item["lat"], item["lon"] = TOKYO_TO_WGS84.transform(float(location["la"]), float(location["lo"]))
            item["website"] = f"https://share.timescar.jp/view/station/detail.jsp?scd={location['cd']}"
            apply_category(Categories.CAR_SHARING, item)
            yield item
