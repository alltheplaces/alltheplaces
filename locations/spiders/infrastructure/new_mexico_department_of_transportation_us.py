from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class NewMexicoDepartmentOfTransportationUSSpider(JSONBlobSpider):
    name = "new_mexico_department_of_transportation_us"
    item_attributes = {
        "operator": "New Mexico Department of Transportation",
        "operator_wikidata": "Q2250917",
        "state": "NM",
    }
    allowed_domains = ["servicev4.nmroads.com"]
    start_urls = ["https://servicev4.nmroads.com/RealMapWAR/GetCameraInfo"]
    locations_key = "cameraInfo"

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["name"]
        item["name"] = feature["title"]
        item["extras"]["contact:webcam"] = (
            "/".join([feature["videoServer"], feature["sdpFileHighRes"]]) + ";" + feature["snapshotFile"]
        )
        item["extras"]["camera:type"] = "fixed"
        apply_category(Categories.SURVEILLANCE_CAMERA, item)
        yield item
