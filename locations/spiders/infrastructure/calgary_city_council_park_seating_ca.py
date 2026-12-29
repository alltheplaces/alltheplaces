from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class CalgaryCityCouncilParkSeatingCASpider(SocrataSpider):
    name = "calgary_city_council_park_seating_ca"
    item_attributes = {"operator": "Calgary City Council", "operator_wikidata": "Q4145705", "state": "AB"}
    host = "data.calgary.ca"
    resource_id = "ikeb-n5bc"
    # Asset codes are reused across different benches and tables.
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        match feature.get("type_description"):
            case "PARKS BENCH" | "MEMORIAL BENCH":
                apply_category(Categories.BENCH, item)
            case "PICNIC TABLE" | "MEMORIAL PICNIC TABLE":
                apply_category(Categories.LEISURE_PICNIC_TABLE, item)
            case "BLEACHER":
                apply_category({"leisure": "bleachers"}, item)
            case _:
                # Games tables and Adirondack chairs have no settled OSM tagging.
                return

        match feature.get("finish_type"):
            case "NATURAL WOOD" | "LACQUERED WOOD":
                item["extras"]["material"] = "wood"
            case "CONCRETE" | "CONCRETE BENCH WALL":
                item["extras"]["material"] = "concrete"
            case "BOULDER" | "BOULDERS":
                item["extras"]["material"] = "stone"
        yield item
