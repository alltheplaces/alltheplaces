from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class TheStandUSSpider(Spider):
    name = "the_stand_us"
    item_attributes = {"brand": "The Stand", "brand_wikidata": "Q133042499"}
    allowed_domains = ["www.thestand.com"]
    start_urls = ["https://www.thestand.com/locations_search/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        config = chompjs.parse_js_object(response.text.split("storeLocatorConfig(", 1)[1])

        for location in config["locations"]:
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["ref"] = location["id"]
            item["street_address"] = item.pop("street")
            item["phone"] = location["phone_number"]
            item["website"] = response.urljoin(location["url"])
            if location.get("google_place_id"):
                item["extras"]["ref:google:place_id"] = location["google_place_id"]

            item["opening_hours"] = self.parse_opening_hours(location)

            apply_category(Categories.RESTAURANT, item)

            yield item

    @staticmethod
    def parse_opening_hours(location: dict) -> OpeningHours:
        oh = OpeningHours()
        for day, ranges in location["structured_hours"].items():
            for rule in ranges:
                oh.add_range(sanitise_day(day), rule["open_time"], rule["close_time"], time_format="%H:%M:%S")
        return oh
