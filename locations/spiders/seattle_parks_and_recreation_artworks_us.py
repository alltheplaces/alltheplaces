from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.arcgis_feature_server import ArcGISFeatureServerSpider


class SeattleParksAndRecreationArtworksUSSpider(ArcGISFeatureServerSpider):
    name = "seattle_parks_and_recreation_artworks_us"
    item_attributes = {"state": "WA"}
    host = "services.arcgis.com"
    context_path = "ZOyb2t4B0UYuYNYH/ArcGIS"
    service_id = "Public_Art"
    layer_id = "0"
    artwork_types = {
        "Bust": "bust",
        "Mural": "mural",
        "Painting": "painting",
        "Scuplture": "sculpture",
        "Sculpture": "sculpture",
        "Scupture": "sculpture",
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["GLOBALID"]
        item["name"] = feature["TITLE"]
        if feature["CONTACTAGE"] == "Seattle Office of Arts & Cultural Affairs":
            item["operator"] = "Seattle Office of Arts & Culture"
        elif feature["CONTACTAGE"] == "Seattle Parks & Recreation":
            item["operator"] = "Seattle Parks and Recreation"
            item["operator_wikidata"] = "Q7442147"
        apply_category(Categories.TOURISM_ARTWORK, item)
        item["extras"]["artist_name"] = feature["ARTIST"]
        if artwork_type := self.artwork_types.get(feature["CLASSIFICA"]):
            item["extras"]["artwork_type"] = artwork_type
        yield item
