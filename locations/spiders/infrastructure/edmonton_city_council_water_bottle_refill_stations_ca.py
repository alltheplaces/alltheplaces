from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilWaterBottleRefillStationsCASpider(SocrataSpider):
    name = "edmonton_city_council_water_bottle_refill_stations_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "dj78-t8ab"
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["name"] = feature["location_name"]
        apply_category(Categories.BOTTLE_REFILL_FOUNTAIN, item)
        if feature["filling_station_type"] == "Hydrant Water Bottle Filling Stations":
            item["extras"]["seasonal"] = "summer"
        yield item
