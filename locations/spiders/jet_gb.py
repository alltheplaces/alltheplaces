from typing import Iterable

from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Fuel, apply_category, apply_yes_no
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

FUELS = {31: Fuel.OCTANE_95, 32: Fuel.DIESEL, 35: Fuel.OCTANE_99}


class JetGBSpider(JSONBlobSpider):
    name = "jet_gb"
    item_attributes = {"brand": "JET", "brand_wikidata": "Q568940"}
    start_urls = ["https://www.jetlocal.co.uk/wp-json/wp/v2/station?per_page=100"]

    def parse(self, response: Response) -> Iterable[Feature | JsonRequest]:
        features = [{**feature.pop("meta"), **feature} for feature in response.json()]
        yield from self.parse_feature_array(response, features)
        if response.meta.get("page") is None:
            for page in range(2, int(response.headers["X-WP-TotalPages"]) + 1):
                yield JsonRequest(f"{self.start_urls[0]}&page={page}", meta={"page": page})

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["name"] = feature["title"]["rendered"]
        item["website"] = feature["link"]
        item["addr_full"] = feature["_station_address"]
        item["lat"] = feature["_station_lat"]
        item["lon"] = feature["_station_lng"]
        for term, fuel in FUELS.items():
            apply_yes_no(fuel, item, term in feature["station-type"])
        apply_category(Categories.FUEL_STATION, item)
        yield item
