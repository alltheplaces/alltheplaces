from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleParksAndRecreationDocksPiersAndFloatsUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_parks_and_recreation_docks_piers_and_floats_us"
    item_attributes = {"operator": "Seattle Parks and Recreation", "operator_wikidata": "Q7442147", "state": "WA"}
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Docks_Piers_and_Floats"
    layer_id = "0"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["GLOBALID"]
        apply_category(Categories.MAN_MADE_PIER, item)
        if feature["TYPE"] == "Fishing Pier":
            item["extras"]["fishing"] = "yes"
        elif feature["TYPE"] == "Swim Float":
            item["extras"]["floating"] = "yes"
        yield item
