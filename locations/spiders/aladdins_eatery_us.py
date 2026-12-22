import re
from typing import Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature


class AladdinsEateryUSSpider(scrapy.Spider):
    name = "aladdins_eatery_us"
    item_attributes = {"brand": "Aladdin's Eatery", "brand_wikidata": "Q4705482"}
    start_urls = ["https://aladdins.com/find-a-location/"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for location in response.css('section[data-locations-instance="locations-page-1"] div.locations-item'):
            item = Feature()
            item["ref"] = location.attrib["data-id"]
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-lng"]
            item["branch"] = location.css("h2::text").get()
            item["street_address"], item["city"], item["state"], item["postcode"] = re.match(
                r"^(.*), ([^,]+), ([A-Z]{2}) (\d{5})$",
                location.css("div.location-full-address.location-address-before-buttons::text").get(),
            ).groups()
            item["phone"] = location.css("div.location-phone a::text").get()

            oh = OpeningHours()
            for rule in location.css("div.times-item"):
                days = rule.css("h3::text").get().split(" - ")
                start = DAYS_FULL.index(days[0])
                end = DAYS_FULL.index(days[-1])
                day_range = [DAYS[(start + i) % 7] for i in range((end - start) % 7 + 1)]
                open_time, close_time = rule.css("p::text").get().replace(" ", "").split("-")
                oh.add_days_range(day_range, open_time, close_time, time_format=["%I:%M%p", "%I%p"])
            item["opening_hours"] = oh

            apply_category(Categories.RESTAURANT, item)
            apply_category({"cuisine": "lebanese"}, item)
            yield item
