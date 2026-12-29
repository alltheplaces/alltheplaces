import json
import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class BonesSpider(Spider):
    name = "bones"
    item_attributes = {"brand": "Bone's", "brand_wikidata": "Q9661352"}
    start_urls = ["https://bones.dk/find-restaurant/"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Request]:
        data = json.loads(re.search(r"var map_json = (\{.*?\});", response.text, re.S).group(1))
        for location in data["restaurants"]:
            item = Feature()
            item["branch"] = location["name"]
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            item["country"] = "GL" if location["region"] == "Grønland" else "DK"
            item["website"] = response.urljoin(location["url"])
            item["ref"] = location["url"].strip("/").split("/")[-1]
            yield Request(item["website"], callback=self.parse_store, meta={"item": item})

    def parse_store(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        item = response.meta["item"]
        for ld_obj in LinkedDataParser.iter_linked_data(response):
            if restaurant := ld_obj.get("mainEntity"):
                ld_item = LinkedDataParser.parse_ld(restaurant)
                for field in ["street_address", "city", "postcode", "phone", "opening_hours", "image"]:
                    if ld_item.get(field):
                        item[field] = ld_item[field]
                break
        apply_category(Categories.RESTAURANT, item)
        yield item
