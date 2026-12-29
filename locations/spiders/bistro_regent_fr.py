import json
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class BistroRegentFRSpider(Spider):
    name = "bistro_regent_fr"
    item_attributes = {"brand": "Bistro Régent", "brand_wikidata": "Q98967977"}
    start_urls = ["https://bistro-regent.fr/fr/page/nos-restaurants"]

    def parse(self, response: Response, **kwargs) -> Iterable[Feature]:
        for location in response.css("[data-object]"):
            data = json.loads(location.attrib["data-object"])
            address = data["address"]
            item = Feature()
            item["ref"] = data["id"]
            # The source's city field is a locality label, not a commune, so it is kept as the branch name
            item["branch"] = " ".join(address["city"].split())
            if address["number"]:
                item["housenumber"] = str(address["number"])
            item["street"] = address["street"]
            item["postcode"] = address["zipCode"]
            item["lat"] = address["localisation"]["latitude"]
            item["lon"] = address["localisation"]["longitude"]
            item["phone"] = data["phone"]
            item["email"] = data["email"]
            item["website"] = data["restaurantUrl"]
            apply_category(Categories.RESTAURANT, item)
            yield item
