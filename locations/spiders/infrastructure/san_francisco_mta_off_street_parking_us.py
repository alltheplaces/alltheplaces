from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SanFranciscoMtaOffStreetParkingUSSpider(ArcGISFeatureServerSpider):
    name = "san_francisco_mta_off_street_parking_us"
    item_attributes = {"state": "CA"}
    host = "services.sfmta.com"
    context_path = "arcgis"
    service_id = "DataSF/master"
    layer_id = "20"
    owners = {
        "SFMTA": ("San Francisco Municipal Transportation Agency", "Q7414072"),
        "RPD": ("San Francisco Recreation & Park Department", "Q14683875"),
        "PORT": ("Port of San Francisco", "Q3398575"),
        "CALTRANS": ("Caltrans", "Q127743"),
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = str(feature["OSP_ID"])
        item["name"] = feature["FACILITY_NAME"]
        item["website"] = feature["WEB_SITE"]
        item["extras"]["owner"], item["extras"]["owner:wikidata"] = self.owners[feature["OWNER"].upper()]
        apply_category(Categories.PARKING, item)
        item["extras"]["parking"] = "multi-storey" if feature["FACILITY_TYPE"] == "G" else "surface"
        item["extras"]["capacity"] = str(feature["CAPACITY"])
        yield item
