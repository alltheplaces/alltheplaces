import math
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BlueRhinoPRUSSpider(Spider):
    name = "blue_rhino_pr_us"
    item_attributes = {"brand": "Blue Rhino", "brand_wikidata": "Q65681213"}
    allowed_domains = ["bluerhino.com"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield self.make_request(24, -125, 50, -66)  # Contiguous US
        yield self.make_request(51, -180, 72, -129)  # Alaska
        yield self.make_request(18, -161, 23, -154)  # Hawaii
        yield self.make_request(17, -68, 19, -64)  # Puerto Rico

    def make_request(self, south: float, west: float, north: float, east: float) -> JsonRequest:
        lat, lon = (south + north) / 2, (west + east) / 2
        # The circle around the box in miles, at 69.2 miles per degree. The API only accepts whole miles.
        radius = 69.2 * math.hypot(north - lat, (east - lon) * math.cos(math.radians(south)))
        return JsonRequest(
            url=f"https://bluerhino.com/api/propane/getretailersnearpoint?latitude={lat:.6f}&longitude={lon:.6f}&radius={math.ceil(radius)}&name=&type=&top=100000&cache=false",
            cb_kwargs={"box": (south, west, north, east), "radius": radius},
        )

    def parse(self, response: TextResponse, box: tuple[float, float, float, float], radius: float) -> Any:
        locations = response.json()["Data"]

        # Only the 10 nearest locations are returned, so split the box until they reach its corners.
        if response.json()["TotalCount"] > len(locations) and locations[-1]["Distance"] < radius:
            south, west, north, east = box
            lat, lon = (south + north) / 2, (west + east) / 2
            yield self.make_request(south, west, lat, lon)
            yield self.make_request(south, lon, lat, east)
            yield self.make_request(lat, west, north, lon)
            yield self.make_request(lat, lon, north, east)

        for row in locations:
            properties = {
                "lat": row["Latitude"],
                "lon": row["Longitude"],
                "ref": row["RetailKey"],
                "located_in": row["RetailName"],
                "street_address": merge_address_lines([row["Address1"], row["Address2"], row["Address3"]]),
                "city": row["City"],
                "state": row["State"],
                "postcode": row["Zip"],
                "country": row["Country"],
                "phone": row["Phone"],
                "extras": {"check_date": row["LastDeliveryDate"].split("T", 1)[0]},
            }
            if properties["state"] == "PR":
                properties["country"] = properties.pop("state")
            if fax_number := row["Fax"].strip():
                properties["extras"]["fax"] = fax_number
            yield Feature(**properties)
