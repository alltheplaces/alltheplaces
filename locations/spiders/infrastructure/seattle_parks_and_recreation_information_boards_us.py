from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleParksAndRecreationInformationBoardsUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_parks_and_recreation_information_boards_us"
    item_attributes = {"operator": "Seattle Parks and Recreation", "operator_wikidata": "Q7442147", "state": "WA"}
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Park_Signs"
    layer_id = "0"
    # Other sign types (parking, park hours, prohibitions, ...) are ordinary signs, not information boards.
    where_query = "SIGN_TP IN ('INTERPRETIVE', 'KIOSK')"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["GLOBALID"]
        apply_category(Categories.TOURISM_INFORMATION, item)
        item["extras"]["information"] = "board"
        yield item
