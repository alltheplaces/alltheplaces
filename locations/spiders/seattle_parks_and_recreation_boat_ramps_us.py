from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleParksAndRecreationBoatRampsUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_parks_and_recreation_boat_ramps_us"
    item_attributes = {"operator": "Seattle Parks and Recreation", "operator_wikidata": "Q7442147", "state": "WA"}
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Boat_Ramps"
    layer_id = "0"
    where_query = "STATUS = 'Open'"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["GLOBALID"]
        item["name"] = feature["LOC_NAME"]
        apply_category(Categories.LEISURE_SLIPWAY, item)
        apply_yes_no("fee", item, feature["PAYMENT_TYPE"] == "Paid", False)
        apply_yes_no("canoe", item, feature["VESSEL_TYP"] == "Hand-Carried Vessels")
        yield item
