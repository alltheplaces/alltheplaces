import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class JackAstorsCASpider(Spider):
    name = "jack_astors_ca"
    item_attributes = {"brand": "Jack Astor's", "brand_wikidata": "Q6111066"}
    start_urls = ["https://jackastors.com/"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = json.loads(re.search(r"window\.globalLocationJson = (\[.*?\]);", response.text, re.DOTALL).group(1))
        for province in data:
            for city in province["cities"]:
                for location in city["locations"]:
                    item = DictParser.parse(location)
                    item["street_address"] = location["address"]
                    item["state"] = location["province"]
                    item["postcode"] = location["postal"]
                    title = item.pop("name").strip()
                    if title.replace(".", "") != location["city"].strip().replace(".", ""):
                        item["branch"] = title
                    item["website"] = "https://jackastors.com/"
                    item["opening_hours"] = OpeningHours()
                    for line in location["hours"].splitlines():
                        day, hours = line.split(": ", 1)
                        if hours == "CLOSED":
                            item["opening_hours"].set_closed(day)
                        else:
                            open_time, close_time = hours.split(" - ")
                            item["opening_hours"].add_range(day, open_time, close_time, time_format="%I:%M %p")
                    apply_category(Categories.RESTAURANT, item)
                    yield item
