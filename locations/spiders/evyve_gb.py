import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class EvyveGBSpider(Spider):
    name = "evyve_gb"
    item_attributes = {"operator": "evyve", "operator_wikidata": "Q116698197"}
    start_urls = ["https://evyve.co.uk/locations/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(
            re.search(
                r"propertyLocations = JSON\.parse\('(\[.+])'",
                response.xpath('//script[contains(text(), "propertyLocations")]/text()').get(),
            ).group(1)
        ):
            if location["visibility"] != "public":
                continue
            item = DictParser.parse(location)
            address = location["location"]["address"]
            # The other address lines only repeat the postcode and city.
            if address["address1"] != address["zip"]:
                item["street_address"] = address["address1"]
            item["city"] = address["city"]
            item["postcode"] = address["zip"]
            item["lat"] = location["location"]["coordinates"]["latitude"]
            item["lon"] = location["location"]["coordinates"]["longitude"]
            if location["LocationUrl"]:
                item["website"] = response.urljoin(location["LocationUrl"])
            apply_category(Categories.CHARGING_STATION, item)

            yield item
