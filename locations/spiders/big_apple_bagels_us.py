import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class BigAppleBagelsUSSpider(Spider):
    name = "big_apple_bagels_us"
    item_attributes = {"brand": "Big Apple Bagels", "brand_wikidata": "Q4904937"}
    start_urls = ["https://bigapplebagels.com/locations/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        # Store data is embedded in the page as the JSON argument of the WP Google Map Gold .maps() call
        config, _ = json.JSONDecoder().raw_decode(response.text[response.text.find(".maps(") + len(".maps(") :])
        for place in config["places"]:
            item = Feature()
            item["ref"] = place["id"]
            item["lat"] = place["location"]["lat"]
            item["lon"] = place["location"]["lng"]
            item["addr_full"] = place["address"]
            if match := re.fullmatch(r"(.+), ([^,]+), ([A-Z]{2}),? (\d{5}), USA", place["address"]):
                item["street_address"], item["city"], item["state"], item["postcode"] = match.groups()
            item["phone"] = place["location"]["extra_fields"]["%phone%"]
            item["website"] = place["location"]["redirect_permalink"]
            apply_category(Categories.FAST_FOOD, item)
            yield item
