import html
import json
import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class AromaJoesUSSpider(Spider):
    name = "aroma_joes_us"
    item_attributes = {"brand": "Aroma Joe's", "brand_wikidata": "Q96475501"}
    start_urls = ["https://aromajoes.com/who-we-are/locations/"]

    def parse(self, response):
        locations = json.loads(response.css("#search-location-map::attr(data-locations)").get())
        for location in locations:
            if "hiring" in location["title"].lower() or "soon" in location["phone"].lower():
                continue
            item = DictParser.parse(location["location_address"])
            item["name"] = None
            item["ref"] = location["location_address"]["place_id"]
            item["extras"]["ref:google:place_id"] = location["location_address"]["place_id"]
            item["phone"] = location["phone"]
            if hours := location["hours"]:
                oh = OpeningHours()
                oh.add_ranges_from_string(re.sub(r"<[^>]+>", " ", html.unescape(hours)))
                item["opening_hours"] = oh
            apply_category(Categories.CAFE, item)
            yield item
