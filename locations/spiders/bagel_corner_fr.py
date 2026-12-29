from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature, set_planned
from locations.json_blob_spider import JSONBlobSpider


class BagelCornerFRSpider(JSONBlobSpider):
    name = "bagel_corner_fr"
    item_attributes = {"brand": "Bagel Corner", "brand_wikidata": "Q104649272"}
    start_urls = ["https://restaurants.bagelcorner.fr/wp-content/uploads/ssf-wp-uploads/ssf-data.json"]
    locations_key = "item"
    name_is_branch = True

    def pre_process_data(self, location: dict) -> None:
        location["name"] = location.pop("location")
        location["website"] = location.pop("exturl")
        # Let the country pipeline resolve overseas territories from coordinates.
        location.pop("country")

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if "(Ouvre bientôt)" in item["branch"]:
            set_planned(item)
        item["branch"] = (
            item["branch"].split("<br>")[0].split("(Ouvre bientôt)")[0].removeprefix("Bagel Corner").strip()
        )
        apply_category(Categories.FAST_FOOD, item)
        yield item
