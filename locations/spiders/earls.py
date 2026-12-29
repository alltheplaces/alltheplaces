from typing import Any, Iterable

import chompjs
import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}


class EarlsSpider(scrapy.Spider):
    name = "earls"
    item_attributes = {"brand": "Earls", "brand_wikidata": "Q5326525"}
    start_urls = ["https://earls.ca/locations/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        script = response.xpath('//script[contains(text(), "var allLocations")]/text()').get()
        for store in chompjs.parse_js_object(script.split("var allLocations =")[-1]):
            item = Feature()
            item["ref"] = str(store["id"])
            item["branch"] = store["name"].removeprefix("Earls ")
            item["street_address"] = store["address1"]
            city_state = store["address2"].replace(",", " ").split()
            item["city"] = " ".join(city_state[:-1])
            item["state"] = city_state[-1]
            item["country"] = "CA" if item["state"] in PROVINCES else "US"
            item["phone"] = store["phone"]
            item["website"] = response.urljoin("/locations/{}/".format(store["slug"]))
            item["lat"] = store["lat"]
            item["lon"] = store["long"]
            if float(item["lon"]) > 0:
                item["lon"] = -float(item["lon"])
            apply_category(Categories.RESTAURANT, item)
            item["extras"]["cuisine"] = "american"
            yield item
