from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.google_url import url_to_coords
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class PathfinderEducationCentreINSpider(JSONBlobSpider):
    name = "pathfinder_education_centre_in"
    item_attributes = {
        "name": "Pathfinder Education Centre",
        "brand": "Pathfinder Education Centre",
        "brand_wikidata": "Q142415936",
    }
    start_urls = ["https://api.pathfinder.edu.in/api/centres/"]
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature["name"] = feature.pop("centre")
        feature["phone"] = feature.pop("mobile")
        feature["latitude"], feature["longitude"] = url_to_coords(feature["location"])

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.PREP_SCHOOL, item)
        yield item
