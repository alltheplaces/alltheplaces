from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.items import Feature

QUERY = """query Search($aroundLatLng: String, $aroundRadius: Float) {
  search(aroundLatLng: $aroundLatLng, aroundRadius: $aroundRadius) {
    searchStore { numeroUbicacion nombreUbicacion calle numExt colonia cP delMun estado numeroTelefonico1 geoloc { lat lng } }
  }
}"""


class ComexMXSpider(Spider):
    name = "comex_mx"
    item_attributes = {"brand": "Comex", "brand_wikidata": "Q5151654", "name": "Comex"}
    # robots.txt on the API host never answers, and the request waiting on it is dropped.
    custom_settings = {"ROBOTSTXT_OBEY": False}

    # The search returns at most the 20 nearest stores within the radius, so a cell that hits
    # the cap is split into four smaller cells.
    MAX_RESULTS = 20

    async def start(self) -> AsyncIterator[JsonRequest]:
        for lat in range(14, 33, 2):
            for lon in range(-118, -86, 2):
                yield self.make_request(lat + 1, lon + 1, 1)

    def make_request(self, lat: float, lon: float, half_size: float) -> JsonRequest:
        # Circumradius of the cell in metres, using the length of a degree of latitude for both axes.
        radius = round(half_size * 111_320 * 2**0.5)
        return JsonRequest(
            "https://comex-estore-bff.ppg.com/graphql",
            data={"query": QUERY, "variables": {"aroundLatLng": f"{lat}, {lon}", "aroundRadius": radius}},
            cb_kwargs={"lat": lat, "lon": lon, "half_size": half_size},
        )

    def parse(self, response: Response, lat: float, lon: float, half_size: float) -> Any:
        stores = response.json()["data"]["search"]["searchStore"]
        if len(stores) == self.MAX_RESULTS:
            if half_size < 0.001:
                self.logger.warning(f"Results may be truncated around {lat}, {lon}")
            else:
                for dlat in (-0.5, 0.5):
                    for dlon in (-0.5, 0.5):
                        yield self.make_request(lat + dlat * half_size, lon + dlon * half_size, half_size / 2)

        for store in stores:
            item = Feature()
            item["ref"] = store["numeroUbicacion"]
            item["branch"] = store["nombreUbicacion"]
            item["street"] = store["calle"]
            item["housenumber"] = store["numExt"]
            item["extras"]["addr:suburb"] = store["colonia"]
            item["postcode"] = store["cP"]
            item["city"] = store["delMun"]
            item["state"] = store["estado"]
            item["phone"] = store["numeroTelefonico1"]
            item["lat"] = store["geoloc"]["lat"]
            item["lon"] = store["geoloc"]["lng"]
            apply_category(Categories.SHOP_PAINT, item)
            yield item
