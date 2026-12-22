from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilPlaygroundsCASpider(SocrataSpider):
    name = "edmonton_city_council_playgrounds_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "9nqb-w48x"
    no_refs = True  # The "id" field is shared by every playground in the same park.
    surfaces = {
        "Engineered Wood Fibre": "woodchips",
        "Pour In Place Rubber": "rubber",
        "Sand": "sand",
    }

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        item["ref"] = None
        apply_category(Categories.LEISURE_PLAYGROUND, item)
        if surface := self.surfaces.get(feature["surface_type"]):
            item["extras"]["surface"] = surface
        apply_yes_no("wheelchair", item, feature["accessibility"] == "Wheelchair Accessible")
        yield item
