import re
from typing import Any, Iterable

import chompjs
from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature


class EuroreparFRSpider(Spider):
    name = "eurorepar_fr"
    item_attributes = {"brand": "Eurorepar", "brand_wikidata": "Q117873546"}
    start_urls = ["https://www.eurorepar.fr/nos-garages.html"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for marker in re.findall(r"listMarkers\.push\(\s*(\{.*?\})\s*\)", response.text, re.S):
            garage = chompjs.parse_js_object(marker)
            item = Feature()
            item["ref"] = garage["id"]
            item["branch"] = garage["name"]
            item["street_address"] = garage["address"]
            item["postcode"] = garage["zipcode"]
            item["city"] = garage["city"]
            item["phone"] = garage["tel"]
            item["email"] = garage["email"]
            item["lat"] = float(garage["lat"])
            item["lon"] = float(garage["long"])
            item["website"] = garage["url"]
            apply_category(Categories.SHOP_CAR_REPAIR, item)
            yield item
