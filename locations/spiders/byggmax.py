import json
import re
from collections import Counter
from urllib.parse import urlparse

import scrapy
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DK, DAYS_FI, DAYS_NO, DAYS_SE, OpeningHours, day_range, sanitise_day
from locations.items import Feature


class ByggmaxSpider(scrapy.Spider):
    name = "byggmax"
    item_attributes = {"brand": "Byggmax", "brand_wikidata": "Q10438182"}
    start_urls = [
        "https://www.byggmax.se/butiker",
        "https://www.byggmax.no/butikker",
        "https://www.byggmax.fi/myym%C3%A4l%C3%A4t",
        "https://www.byggmax.dk/butikker",
    ]
    LOCATORS = {
        "www.byggmax.se": ("SE", DAYS_SE),
        "www.byggmax.no": ("NO", DAYS_NO),
        "www.byggmax.fi": ("FI", DAYS_FI),
        "www.byggmax.dk": ("DK", DAYS_DK),
    }

    def parse(self, response: TextResponse, **kwargs):
        country, days_mapper = self.LOCATORS[urlparse(response.url).hostname]
        shops, _ = json.JSONDecoder().raw_decode(response.text[response.text.index("shops: ") + len("shops: ") :])
        phone_counts = Counter(shop["info"]["phone_number"] for shop in shops["all"])
        for shop in shops["all"]:
            info = shop["info"]
            item = Feature(
                {
                    "ref": info["store_number"],
                    "street_address": info["street_address"],
                    "city": info["city"],
                    "postcode": info["zip_code"],
                    "country": country,
                    "lat": info["latitude"],
                    "lon": info["longitude"],
                    "website": re.search(r'href="([^"]+)"', shop["content"]).group(1),
                }
            )
            if info["name"] != info["city"]:
                item["branch"] = info["name"]
            if phone_counts[info["phone_number"]] == 1:
                item["phone"] = info["phone_number"]
            oh = OpeningHours()
            for entry in info["opening_hours"]:
                if "-" in entry["day"]:
                    start_day, end_day = entry["day"].split("-", maxsplit=1)
                else:
                    start_day = end_day = entry["day"]
                for day in day_range(sanitise_day(start_day, days_mapper), sanitise_day(end_day, days_mapper)):
                    if entry["is_closed"] == "1":
                        oh.set_closed(day)
                    else:
                        oh.add_range(day, entry["from"], entry["to"])
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_DOITYOURSELF, item)
            yield item
