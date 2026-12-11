from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilGritBinsCASpider(SocrataSpider):
    name = "edmonton_city_council_grit_bins_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "w2gh-mefg"
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.GRIT_BIN, item)
        yield item
