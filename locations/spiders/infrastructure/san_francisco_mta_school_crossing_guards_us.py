from typing import Iterable

from scrapy.http import Response

from locations.categories import apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SanFranciscoMtaSchoolCrossingGuardsUSSpider(ArcGISFeatureServerSpider):
    name = "san_francisco_mta_school_crossing_guards_us"
    item_attributes = {
        "operator": "San Francisco Municipal Transportation Agency",
        "operator_wikidata": "Q7414072",
        "state": "CA",
    }
    host = "services.sfmta.com"
    context_path = "arcgis"
    service_id = "DataSF/master"
    layer_id = "13"
    where_query = "NUM_GUARDS > 0"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = str(feature["CNN"])
        apply_category({"highway": "crossing", "crossing:supervision": "attendant"}, item)
        yield item
