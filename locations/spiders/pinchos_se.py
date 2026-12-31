import json
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class PinchosSESpider(Spider):
    name = "pinchos_se"
    item_attributes = {"brand": "Pinchos", "brand_wikidata": "Q42298558"}
    start_urls = ["https://www.pinchos.se/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        for location in data["props"]["initialState"]["api"]["restaurants"]:
            item = Feature()
            item["ref"] = location["id"]
            item["lat"] = location["location"]["coordinates"][0]
            item["lon"] = location["location"]["coordinates"][1]
            item["street_address"] = location["visitationAddress"]["addressLine1"]
            item["city"] = location["visitationAddress"]["city"]
            item["postcode"] = location["visitationAddress"]["zipCode"]
            item["email"] = location["contact"]["email"]
            item["website"] = f"https://www.pinchos.se/restaurant/{location['id']}"
            oh = OpeningHours()
            for entry in location["openHours"][:7]:
                day, _, times = entry.partition(": ")
                if times == "Closed":
                    oh.set_closed(sanitise_day(day))
                elif times.endswith("Late"):
                    break  # no closing time given, and a partial week would read as closed
                else:
                    start_time, end_time = times.split(" - ")
                    oh.add_range(sanitise_day(day), start_time, end_time, "%I:%M %p")
            else:
                item["opening_hours"] = oh
            apply_category(Categories.RESTAURANT, item)
            yield item
