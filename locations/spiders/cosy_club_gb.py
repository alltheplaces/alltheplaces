from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CosyClubGBSpider(JSONBlobSpider):
    name = "cosy_club_gb"
    item_attributes = {"brand": "Cosy Club", "brand_wikidata": "Q108443521"}
    start_urls = ["https://content.cosyclub.co.uk/wp-json/wp/v2/location?per_page=100"]
    name_is_branch = True

    def pre_process_data(self, feature: dict, **kwargs) -> None:
        feature.update(feature.pop("acf"))
        feature["name"] = feature["title"]["rendered"]
        feature["website"] = feature["link"]

    def post_process_item(self, item: Feature, response: TextResponse, location: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.RESTAURANT, item)
        yield item
