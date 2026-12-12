import math
from collections.abc import AsyncIterator, Iterable

import chompjs
from scrapy import FormRequest
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.geo import postal_regions
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

MAX_RESULTS = 10
INITIAL_SPACING_KM = 12
FOLLOW_UP_RADIUS_KM = 8


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    dlat = math.radians(b[0] - a[0])
    dlon = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return 6371 * math.hypot(dlat, dlon)


class BetfredGBSpider(JSONBlobSpider):
    name = "betfred_gb"
    allowed_domains = ["www.betfredgroup.com"]
    item_attributes = {"brand": "Betfred", "brand_wikidata": "Q4897425"}
    requires_proxy = True

    async def start(self) -> AsyncIterator[FormRequest]:
        self.regions = {
            region["postal_region"]: (float(region["latitude"]), float(region["longitude"]))
            for region in postal_regions("GB")
        }
        self.requested = set()
        spaced = []
        for code, point in self.regions.items():
            if all(distance_km(point, other) > INITIAL_SPACING_KM for other in spaced):
                spaced.append(point)
                self.requested.add(code)
                yield self.search_request(code)

    def search_request(self, code: str) -> FormRequest:
        return FormRequest(
            url="https://www.betfredgroup.com/shop-locator/",
            formdata={"submitted": "true", "location": code},
            cb_kwargs={"code": code},
        )

    def parse(self, response: TextResponse, code: str) -> Iterable[Feature | FormRequest]:
        features = self.extract_json(response)
        yield from self.parse_feature_array(response, features)
        # A full page means the search was truncated, so search the nearby postal regions too
        if len(features) >= MAX_RESULTS:
            for other, point in self.regions.items():
                if other not in self.requested and distance_km(self.regions[code], point) <= FOLLOW_UP_RADIUS_KM:
                    self.requested.add(other)
                    yield self.search_request(other)

    def extract_json(self, response: TextResponse) -> list:
        if script := response.xpath('//script[contains(text(), "const json")]/text()').get():
            return chompjs.parse_js_object(script[script.index("const json") :])
        return []

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        oh = OpeningHours()
        oh.add_ranges_from_string(feature.get("OpeningHoursDescription", ""))
        item["opening_hours"] = oh
        apply_category(Categories.SHOP_BOOKMAKER, item)
        yield item
