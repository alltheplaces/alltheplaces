from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilAthleticsTracksCASpider(SocrataSpider):
    name = "edmonton_city_council_athletics_tracks_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "ykrg-bwt7"
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.LEISURE_TRACK, item)
        item["extras"]["sport"] = "athletics"
        yield item
