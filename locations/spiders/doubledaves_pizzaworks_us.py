import json
import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class DoubledavesPizzaworksUSSpider(Spider):
    name = "doubledaves_pizzaworks_us"
    item_attributes = {
        "brand": "DoubleDave's Pizzaworks",
        "brand_wikidata": "Q5299628",
    }
    start_urls = ["https://www.doubledaves.com/locations/"]

    def parse(self, response: TextResponse) -> Iterable[Request]:
        start = response.text.find('[{"coming_soon"')
        locations, _ = json.JSONDecoder().raw_decode(response.text[start:])
        for location in locations:
            item = Feature()
            item["ref"] = str(location["id"])
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["website"] = location["permalink"]
            item["phone"] = re.sub(r"<[^>]+>", "", location["phone_number"])
            lines = [line.strip() for line in re.split(r"<br\s*/?>", location["address"])]
            if ", United States, " in lines[-1]:
                parts = lines[-1].split(", ")
                item["street_address"] = parts[0]
                item["city"] = parts[1]
                item["state"] = parts[2]
                item["postcode"] = parts[-1]
            else:
                item["street_address"] = merge_address_lines(lines[:-1])
                city, _, rest = lines[-1].partition(", ")
                item["city"] = city
                item["state"] = rest.split()[0]
                item["postcode"] = rest.split()[-1]
            if location["title"] != item["city"]:
                item["branch"] = location["title"]
            apply_category(Categories.RESTAURANT, item)
            yield Request(location["permalink"], callback=self.parse_store, meta={"item": item})

    def parse_store(self, response: TextResponse) -> Iterable[Feature]:
        item = response.meta["item"]
        oh = OpeningHours()
        for row in response.css(".hour-type-store .location-hours-breakdown .grid-cell"):
            day = sanitise_day(row.css(".day::text").get().rstrip(":"))
            hours = row.css(".hours::text").get()
            if hours == "Closed":
                oh.set_closed(day)
            else:
                start, end = re.split(r"[—-]", hours)
                oh.add_range(day, start.strip(), end.strip(), time_format=["%I:%M%p", "%I%p"])
        item["opening_hours"] = oh
        yield item
