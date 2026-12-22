from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.licenses import Licenses
from locations.pipelines.address_clean_up import merge_address_lines
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider

GRADES = {"PK": "PK", "KG": "K"} | {f"{grade:02}": str(grade) for grade in range(1, 13)}


class NcesPublicSchoolsSpider(ArcGISFeatureServerSpider):
    name = "nces_public_schools"
    dataset_attributes = ArcGISFeatureServerSpider.dataset_attributes | Licenses.US_PUBLIC_DOMAIN.value
    host = "nces.ed.gov"
    context_path = "opengis"
    service_id = "K12_School_Locations/EDGE_ADMINDATA_PUBLICSCH_2425"
    server_type = "MapServer"
    layer_id = "1"
    field_names = [
        "NCESSCH",
        "LEA_NAME",
        "SCH_NAME",
        "LSTREET1",
        "LSTREET2",
        "LCITY",
        "LSTATE",
        "LZIP",
        "PHONE",
        "GSLO",
        "GSHI",
    ]
    where_query = "SY_STATUS_TEXT NOT IN ('Inactive', 'Future') AND VIRTUAL <> 'Full Virtual'"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["NCESSCH"]
        item["name"] = feature["SCH_NAME"]
        item["operator"] = feature["LEA_NAME"]
        item["street_address"] = merge_address_lines([feature["LSTREET1"], feature["LSTREET2"]])
        item["city"] = feature["LCITY"]
        item["state"] = feature["LSTATE"].strip()
        item["country"] = item["state"] if item["state"] in ("AS", "GU", "MP", "PR", "VI") else "US"
        item["postcode"] = feature["LZIP"]
        if feature["GSLO"] in GRADES and feature["GSHI"] in GRADES:
            item["extras"]["grades"] = "-".join(dict.fromkeys([GRADES[feature["GSLO"]], GRADES[feature["GSHI"]]]))
        apply_category(Categories.SCHOOL, item)
        yield item
