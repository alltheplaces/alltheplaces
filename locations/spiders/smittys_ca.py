import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class SmittysCASpider(Spider):
    name = "smittys_ca"
    item_attributes = {"brand": "Smitty's", "brand_wikidata": "Q7545728"}
    allowed_domains = ["smittys.ca"]
    start_urls = ["https://smittys.ca/locations/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        locations = {}
        raw_locations, _ = json.JSONDecoder().raw_decode(
            response.text, response.text.index('"locations":') + len('"locations":')
        )
        for location in raw_locations:
            locations[location["ID"]] = location

        for card in response.css("div.location-info-wrapper"):
            ref = re.search(r"info-wrapper-(\d+)", card.attrib["class"]).group(1)
            location = locations[ref]

            item = Feature()
            item["ref"] = ref
            item["lat"] = location["lat"]
            item["lon"] = location["lng"]
            if " - " in location["title"]:
                item["city"], item["branch"] = location["title"].split(" - ", 1)
            else:
                item["city"] = location["title"]
            if street_address := card.css("a.location-detail::text").get("").strip().removesuffix(","):
                item["street_address"] = street_address
            item["phone"] = card.css("a.telephone-location::text").get()
            item["website"] = response.css(f"li#gmw-single-post-{ref} div.gmw-item-title a::attr(href)").get()

            oh = OpeningHours()
            for day_hours in card.css("div.days_hours_wrapper")[0].css("div.day_hours"):
                day = day_hours.css("div.days::text").get("").strip()
                if day == "Temporarily Closed":
                    oh.set_closed(DAYS)
                    break
                if hours := day_hours.css("div.hours::text").get("").strip():
                    oh.add_ranges_from_string(f"{day} {hours}")
            item["opening_hours"] = oh

            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "pancake"

            yield item
