from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.socrata import SocrataSpider


class EdmontonCityCouncilToiletsCASpider(SocrataSpider):
    name = "edmonton_city_council_toilets_ca"
    item_attributes = {"operator": "Edmonton City Council", "operator_wikidata": "Q5339025", "state": "AB"}
    host = "data.edmonton.ca"
    resource_id = "fw8s-c5qn"
    no_refs = True

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if "Permanent" in feature.get("hours_of_operation", ""):
            return
        item["name"] = feature["location_name"]
        if website := feature.get("web_link"):
            item["website"] = website if website.startswith("http") else "https://" + website
        if item.get("phone") == "311":
            item["phone"] = None
        apply_category(Categories.TOILETS, item)
        yield item
