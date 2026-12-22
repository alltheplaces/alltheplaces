from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleParksAndRecreationFitnessStationsUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_parks_and_recreation_fitness_stations_us"
    item_attributes = {"operator": "Seattle Parks and Recreation", "operator_wikidata": "Q7442147", "state": "WA"}
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Exercise_equipment"
    layer_id = "0"
    where_query = "EX_EQUIP_LIFE_CYCLE <> 'REMOVED'"
    equipment_types = {
        "CHEST/SHOULDER PRESS": "chest_press",
        "ELLIPTICAL": "elliptical_trainer",
        "LEG PRESS": "leg_press",
        "PARALLEL BARS": "parallel_bars",
        "PULL/PUSH UP BAR": "horizontal_bar",
        "ROWER": "rower",
        "TWISTER": "ab_twist",
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["GLOBALID"]
        apply_category(Categories.LEISURE_FITNESS_STATION, item)
        if equipment_type := self.equipment_types.get(feature["EX_EQUIP_TP"]):
            item["extras"]["fitness_station"] = equipment_type
        yield item
