import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature


class EgonNOSpider(Spider):
    name = "egon_no"
    item_attributes = {"brand": "Egon", "brand_wikidata": "Q1298438"}
    start_urls = ["https://www.egon.no/restauranter"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for region in json.loads(response.xpath("//restaurant-list/@*[name()=':data']").get()):
            for location in region["restaurants"]:
                if not location["address"]:
                    continue
                item = Feature()
                item["ref"] = location["fullPath"].removesuffix("/").split("/")[-1]
                item["branch"] = location["name"].removeprefix("Egon ")
                if match := re.match(r"^(.+?),?\s+(\d{4})\s+(.+)$", location["address"]):
                    item["street_address"] = match.group(1)
                    item["postcode"] = match.group(2)
                    item["city"] = match.group(3)
                else:
                    item["street_address"] = location["address"]
                item["phone"] = location["phone"]
                item["email"] = location["email"]
                item["website"] = response.urljoin(location["fullPath"])
                if location["location"]:
                    item["lat"] = location["location"]["lat"]
                    item["lon"] = location["location"]["lng"]
                apply_category(Categories.RESTAURANT, item)
                yield item
