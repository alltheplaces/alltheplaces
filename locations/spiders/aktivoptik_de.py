import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class AktivoptikDESpider(Spider):
    name = "aktivoptik_de"
    item_attributes = {"brand": "aktivoptik", "brand_wikidata": "Q112084505"}
    start_urls = ["https://aktivoptik.de/filialen/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for href in response.css("a::attr(href)").getall():
            if re.fullmatch(r"https://aktivoptik\.de/filialen/[\w-]+/", href):
                yield response.follow(href, callback=self.parse_store)

    def parse_store(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        store_map = response.css("[data-filiale-karte]")
        item["lat"] = store_map.attrib["data-lat"]
        item["lon"] = store_map.attrib["data-lng"]
        item["branch"] = store_map.attrib["data-name"].removeprefix("aktivoptik ")
        street, _, city_line = store_map.attrib["data-address"].partition(", ")
        item["street_address"] = street
        item["postcode"], _, item["city"] = city_line.partition(" ")
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["website"] = response.url
        item["phone"] = response.css(".st-telefon a::text").get()
        if place_id := response.css('a[href*="placeid="]::attr(href)').get():
            item["extras"]["ref:google:place_id"] = place_id.split("placeid=")[-1]

        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
