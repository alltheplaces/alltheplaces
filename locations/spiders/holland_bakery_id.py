import re
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.items import Feature


class HollandBakeryIDSpider(Spider):
    name = "holland_bakery_id"
    item_attributes = {"brand": "Holland Bakery", "brand_wikidata": "Q19726345"}

    async def start(self) -> AsyncIterator[JsonRequest]:
        yield JsonRequest(
            url="https://www.hollandbakery.co.id/get-group", headers={"X-Requested-With": "XMLHttpRequest"}
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for city in response.json():
            for location in city["detail_toko"]:
                if not location:
                    continue
                item = Feature()
                item["ref"] = location["id"]
                item["branch"] = location["name"].removeprefix("Holland Bakery ")
                lat, lon = location["latitude"], location["longitude"]
                if lat.startswith("10"):
                    lat, lon = lon, lat
                if "°" not in lat:
                    # The decimal point is often misplaced, e.g. "10,671,453,344,418,200" is 106.71453344418200.
                    item["lat"] = re.sub(r"^(-?\d)", r"\1.", re.sub(r"[^\d-]", "", lat))
                    item["lon"] = re.sub(r"^(\d{3})", r"\1.", re.sub(r"\D", "", lon))
                item["phone"] = location["no_telp1"]
                item["street_address"] = location["alamat"]
                item["extras"]["check_date"] = location["updated"]

                yield item
