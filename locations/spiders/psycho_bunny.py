from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


class PsychoBunnySpider(UberallSpider):
    name = "psycho_bunny"
    item_attributes = {"brand": "Psycho Bunny", "brand_wikidata": "Q25052459"}
    key = "Nzch2q2inms0oYYr4DFv840Ubx7kEg"

    def pre_process_data(self, location: dict, **kwargs) -> None:
        if not location["identifier"]:
            location["identifier"] = str(location["id"])
        if location["name"] == "Psycho Bunny":
            location["name"] = None

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        if location["name"] == "Psycho Bunny Offices":
            return
        if location["businessId"] == 2408470 and location["city"] == "Milan":
            return  # Same store as the one listed under the main account
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
