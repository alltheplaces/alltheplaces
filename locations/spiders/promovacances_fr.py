import re
from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.items import Feature


class PromovacancesFRSpider(Spider):
    name = "promovacances_fr"
    item_attributes = {"brand": "Promovacances", "brand_wikidata": "Q3407444"}
    allowed_domains = ["www.promovacances.com"]
    start_urls = ["https://www.promovacances.com/agences-de-voyages/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        # The agency pages now redirect to the home page, so only the list page's data is left
        state = chompjs.parse_js_object(response.xpath('//script[contains(text(), "__INITIAL_STATE__")]/text()').get())
        for region in state["allAgencies"]["agencies"]:
            for agency in region["agencies"]:
                item = Feature()
                item["ref"] = agency["code"]
                item["branch"] = re.sub(r"^((Promovacances?|Agence)\s*-?\s*)+", "", agency["nom"])
                item["street_address"] = agency["adresse"]
                item["city"] = agency["ville"]
                item["postcode"] = agency["codePostal"]
                item["lat"] = agency["latitude"].replace(",", ".")
                item["lon"] = agency["longitude"].replace(",", ".")
                yield item
