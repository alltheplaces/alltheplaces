from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class NewYorkCityDepartmentOfEnvironmentalProtectionFireHydrantsUSSpider(SocrataSpider):
    name = "new_york_city_department_of_environmental_protection_fire_hydrants_us"
    item_attributes = {
        "operator": "New York City Department of Environmental Protection",
        "operator_wikidata": "Q7013162",
        "state": "NY",
    }
    host = "data.cityofnewyork.us"
    resource_id = "5bgh-vtsn"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["unitid"]
        apply_category(Categories.FIRE_HYDRANT, item)
        yield item
