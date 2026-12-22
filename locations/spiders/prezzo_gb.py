import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature


class PrezzoGBSpider(Spider):
    name = "prezzo_gb"
    item_attributes = {"brand": "Prezzo", "brand_wikidata": "Q7242489"}
    allowed_domains = ["www.prezzo.co.uk"]
    start_urls = ["https://www.prezzo.co.uk/restaurants/"]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        start = response.text.index("[", response.text.index("this.isRestaurantList = "))
        locations, _ = json.JSONDecoder().raw_decode(response.text[start:])
        for location in locations:
            yield response.follow(
                location["restaurantLink"], callback=self.parse_restaurant, cb_kwargs={"location": location}
            )

    def parse_restaurant(self, response: TextResponse, location: dict) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = location["restaurantLink"].strip("/").split("/")[-1]
        item["branch"] = location["name"]
        item["addr_full"] = location["address"]
        item["phone"] = location["phonenumber"]
        item["image"] = response.urljoin(location["image"])
        item["website"] = response.url
        coordinates = re.search(r"coordinates = \{ lat: ([\d.-]+), lon: ([\d.-]+) \}", response.text)
        item["lat"], item["lon"] = coordinates.groups()
        oh = OpeningHours()
        for row in response.xpath('//div[contains(@class, "grid-in-times")]//div[contains(@class, "flex")]'):
            day = row.xpath('./div[contains(@class, "shrink")][1]/text()').get()
            hours = row.xpath('./div[contains(@class, "shrink")][2]/text()').get()
            if hours == "Closed":
                oh.set_closed(sanitise_day(day))
            else:
                oh.add_range(sanitise_day(day), *hours.split(" - "))
        item["opening_hours"] = oh
        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "italian"
        yield item
