from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class HighwaysDepartmentStreetLampsHKSpider(ArcGISFeatureServerSpider):
    dataset_attributes = {
        "attribution": "required",
        "attribution:name": "Highways Department/Government of Hong Kong via CSDI Portal",
        "attribution:website": "https://portal.csdi.gov.hk/geoportal/?lang=en&datasetId=hyd_rcd_1629267205229_84645",
        "license": "Terms and Conditions of Use of the CSDI Portal",
        "license:website": "https://portal.csdi.gov.hk/csdi-webpage/doc/TNC",
        "use:commercial": "permit",
    }
    name = "highways_department_street_lamps_hk"
    item_attributes = {"operator": "路政署 Highways Department", "operator_wikidata": "Q2357974"}
    host = "portal.csdi.gov.hk"
    context_path = "server"
    service_id = "common/hyd_rcd_1629267205229_84645"
    layer_id = "0"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["LAMP_NO"]
        apply_category(Categories.STREET_LAMP, item)
        yield item
