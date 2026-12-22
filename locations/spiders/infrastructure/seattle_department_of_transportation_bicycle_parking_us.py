from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleDepartmentOfTransportationBicycleParkingUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_department_of_transportation_bicycle_parking_us"
    item_attributes = {
        "operator": "Seattle Department of Transportation",
        "operator_wikidata": "Q39052410",
        "state": "WA",
    }
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Bicycle_Racks_(Active)"
    layer_id = "0"
    # A few racks have a placeholder location in the Pacific Ocean instead of Seattle.
    where_query = "CURRENT_STATUS = 'INSVC' AND SHAPE_LAT > 47"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["UNITID"]
        apply_category(Categories.BICYCLE_PARKING, item)
        if capacity := feature["RACK_CAPACITY"]:
            item["extras"]["capacity"] = str(capacity)
        yield item
