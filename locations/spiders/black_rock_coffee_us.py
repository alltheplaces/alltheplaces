import re
from typing import Any

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class BlackRockCoffeeUSSpider(Spider):
    name = "black_rock_coffee_us"
    item_attributes = {"brand": "Black Rock Coffee", "brand_wikidata": "Q64225934"}
    start_urls = ["https://www.br.coffee/locations"]

    def parse(self, response: TextResponse, **kwargs: Any) -> Any:
        for location in response.css(".location-card"):
            item = Feature()
            item["ref"] = location.attrib["data-url"]
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-lng"]
            item["branch"] = location.attrib["data-name"]
            item["addr_full"] = location.attrib["data-address"]
            if match := re.fullmatch(r"(.+), ([^,]+), ([A-Z]{2}),? (\d{5})", item["addr_full"]):
                item["street_address"], item["city"], item["state"], item["postcode"] = match.groups()
            item["website"] = response.urljoin(f"/locations/{item['ref']}")
            oh = OpeningHours()
            oh.add_ranges_from_string(" ".join(location.css(".w-richtext p::text").getall()))
            item["opening_hours"] = oh
            apply_category(Categories.CAFE, item)
            yield item
        yield from response.follow_all(response.css(".w-pagination-next::attr(href)"), self.parse)
