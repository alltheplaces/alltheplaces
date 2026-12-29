from typing import Any, AsyncIterator

from pyproj import Geod
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.geo import point_locations
from locations.storefinders.wp_store_locator import WPStoreLocatorSpider

WGS84 = Geod(ellps="WGS84")


class RoyalFarmsSpider(WPStoreLocatorSpider):
    name = "royal_farms"
    item_attributes = {"brand": "Royal Farms", "brand_wikidata": "Q7374169"}
    allowed_domains = ["royalfarms.com"]
    searchable_points_files = ["us_centroids_10mile_radius_state.csv"]
    area_field_filter = ["MD", "DE", "VA", "PA", "NJ", "WV", "NC"]
    search_radius = 10
    max_results = 50
    coarse_points_file = "us_centroids_25mile_radius_state.csv"
    coarse_radius = 25

    def search_request(self, lat: float, lon: float, radius: int, **kwargs: Any) -> JsonRequest:
        return JsonRequest(
            url=f"https://royalfarms.com/wp-admin/admin-ajax.php?action=store_search&lat={lat}&lng={lon}&max_results={self.max_results}&search_radius={radius}",
            **kwargs,
        )

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat, lon in point_locations(self.coarse_points_file, self.area_field_filter):
            yield self.search_request(
                lat, lon, self.coarse_radius, callback=self.parse_coarse, cb_kwargs={"centre": (lat, lon)}
            )

    def parse_coarse(self, response: TextResponse, centre: tuple[float, float], **kwargs: Any) -> Any:
        if response.text.strip() in ("", "0") or len(response.json()) < self.max_results:
            yield from self.parse(response)
            return
        # A full page means the search was truncated, so search the area again with the finer grid
        reach_metres = (self.coarse_radius + self.search_radius) * 1609.344
        for lat, lon in point_locations(self.searchable_points_files, self.area_field_filter):
            if WGS84.inv(centre[1], centre[0], lon, lat)[2] <= reach_metres:
                yield self.search_request(lat, lon, self.search_radius)

    def post_process_item(self, item, response, store):
        amenities = store.get("terms")
        if "Coming Soon" in amenities:
            return
        apply_yes_no(Extras.CAR_WASH, item, "Carwash" in amenities)
        apply_yes_no(Fuel.DIESEL, item, "Diesel Fuel" in amenities)
        apply_yes_no(Fuel.E15, item, "Ethanol 15 Percent" in amenities)
        apply_yes_no(Fuel.E85, item, "Flex Fuel" in amenities)
        apply_yes_no(Fuel.ELECTRIC, item, "EV Charging" in amenities)
        apply_category(Categories.FUEL_STATION, item)
        yield item
