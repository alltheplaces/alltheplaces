import json
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class LockyPTSpider(Spider):
    name = "locky_pt"
    item_attributes = {
        "brand": "Locky",
        "brand_wikidata": "Q127548459",
        "operator": "CTT",
        "operator_wikidata": "Q1024518",
    }
    allowed_domains = ["locations.ctt.pt"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        # Searches are limited to 50 km and 100 results per page.
        for lat, lon in country_iseadgg_centroids(["PT"], 48):
            yield JsonRequest(
                "https://locations.ctt.pt/points/search?perPage=100&offset=0",
                data={
                    "pointTypesDescription": ["Cacifos Locky"],
                    "geographicalCoordinates": {"latitude": str(lat), "longitude": str(lon), "distance": 50000},
                },
                headers={"x-language-code": "pt"},
            )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        if response.url.endswith("offset=0"):
            for offset in range(100, int(response.headers["x-total-count"]), 100):
                yield response.request.replace(url=response.url.replace("offset=0", f"offset={offset}"))
        for point in response.json()["data"]:
            # The same point type also covers CTT Express pickup shops in Spain.
            if not point["pointName"].startswith("CACIFO LOCKY "):
                continue
            item = Feature()
            item["ref"] = point["pointCode"]
            item["lat"] = point["geographicalCoordinates"]["latitude"]
            item["lon"] = point["geographicalCoordinates"]["longitude"]
            item["branch"] = point["pointName"].removeprefix("CACIFO LOCKY ")
            item["street_address"] = point["address"]
            item["postcode"] = point["postalCode"]
            item["opening_hours"] = OpeningHours()
            # dayOfWeek 1 is Monday and 8 is public holidays.
            for rule in json.loads(point["openingHours"]):
                if rule["dayOfWeek"] <= 7:
                    for hours in rule["hours"]:
                        item["opening_hours"].add_range(DAYS[rule["dayOfWeek"] - 1], hours["from"], hours["to"])
            apply_category(Categories.PARCEL_LOCKER, item)
            yield item
