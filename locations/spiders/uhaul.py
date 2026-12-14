import json
import re
from typing import Any, Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

CANADIAN_PROVINCES = {
    "Alberta",
    "British Columbia",
    "Manitoba",
    "New Brunswick",
    "Newfoundland and Labrador",
    "Northwest Territories",
    "Nova Scotia",
    "Nunavut",
    "Ontario",
    "Prince Edward Island",
    "Quebec",
    "Saskatchewan",
    "Yukon",
}


class UhaulSpider(scrapy.Spider):
    name = "uhaul"
    item_attributes = {"brand": "U-Haul", "brand_wikidata": "Q7862902"}
    allowed_domains = ["www.uhaul.com"]
    start_urls = ["https://www.uhaul.com/Locations/US_and_Canada/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[scrapy.Request]:
        for state in response.xpath('//main//ul/li[@class="cell"]/a'):
            yield response.follow(
                state.xpath("@href").get(),
                callback=self.parse_state,
                cb_kwargs={"state": state.xpath("normalize-space()").get()},
            )

    def parse_state(self, response: Response, state: str) -> Iterable[scrapy.Request]:
        for city in response.xpath('//main//ul/li[@class="cell"]/a'):
            yield response.follow(
                city.xpath("@href").get(),
                callback=self.parse_city,
                cb_kwargs={"state": state, "city": city.xpath("normalize-space()").get()},
            )

    def parse_city(self, response: Response, state: str, city: str) -> Iterable[Feature]:
        pins = {}
        if pins_json := re.search(r"mapPins = (\[.*?\]);\s*\n", response.text, re.DOTALL):
            for pin in json.loads(pins_json.group(1)):
                pins[pin["Properties"]["Entity"]] = pin

        for location in response.xpath('//main//li[contains(@class, "callout")][div[@class="map-location"]]'):
            services = {
                service.strip().lower()
                for service in location.xpath('.//ul[@class="sub-nav"]/li/a[normalize-space(@href)]/text()').getall()
            }
            ref = location.xpath('.//ul[@class="sub-nav"]/li/a/@href[. != ""]').re_first(r"/(\d+)/?$")
            if not ref:
                continue

            item = Feature()
            item["ref"] = ref
            item["name"] = location.xpath("normalize-space(.//h3/span[2])").get()
            item["addr_full"] = location.xpath('normalize-space(.//p[@class="collapse"])').get()
            item["city"] = city
            item["state"] = state
            item["country"] = "CA" if state in CANADIAN_PROVINCES else "US"
            item["website"] = response.urljoin(location.xpath('.//ul[@class="sub-nav"]/li/a/@href[. != ""]').get())
            if pin := pins.get(int(ref)):
                item["lat"] = pin["Lat"]
                item["lon"] = pin["Lng"]

            if "trucks" in services or "trailers" in services:
                apply_category(Categories.CAR_RENTAL, item)
            elif "self-storage" in services:
                apply_category(Categories.SHOP_STORAGE_RENTAL, item)

            yield item
