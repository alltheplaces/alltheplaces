from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Vending, add_vending, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleDepartmentOfTransportationParkingMetersUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_department_of_transportation_parking_meters_us"
    item_attributes = {
        "operator": "Seattle Department of Transportation",
        "operator_wikidata": "Q39052410",
        "state": "WA",
    }
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "SDOT_Pay_Stations"
    layer_id = "0"
    where_query = "CURRENT_STATUS = 'INSVC'"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["UNITID"]
        apply_category(Categories.VENDING_MACHINE, item)
        add_vending(Vending.PARKING_TICKETS, item)
        yield item
