from typing import Iterable

import xmltodict
from scrapy import Spider
from scrapy.http import TextResponse

from locations.dict_parser import DictParser
from locations.items import Feature


class SopharmacyBGSpider(Spider):
    name = "sopharmacy_bg"
    item_attributes = {"brand": "SOpharmacy", "brand_wikidata": "Q108852081"}
    start_urls = ["https://api.sopharmacy.bg/occ/v2/BG/pointofservice?type=STORE"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        for location in xmltodict.parse(response.body).get("pointOfServiceList").get("pointOfServices"):
            if location.get("geoPoint").get("latitude") != "0.0":
                location.update(location.pop("address"))
                item = DictParser.parse(location)
                item.pop("street")
                item.pop("name")
                yield item
