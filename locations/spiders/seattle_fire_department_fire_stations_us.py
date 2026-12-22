from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleFireDepartmentFireStationsUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_fire_department_fire_stations_us"
    item_attributes = {
        "operator": "Seattle Fire Department",
        "operator_wikidata": "Q7442098",
        "city": "Seattle",
        "state": "WA",
    }
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Fire_Stations"
    layer_id = "0"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["STNID"]
        if (number := feature["STNID"].removeprefix("SFD ")).isdigit():
            item["name"] = f"Station {number}"
        item["street_address"] = item.pop("addr_full")
        apply_category(Categories.FIRE_STATION, item)
        yield item
