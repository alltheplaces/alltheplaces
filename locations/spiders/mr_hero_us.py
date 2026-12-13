import re
from typing import Any, Iterable

from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature

LOCATION = re.compile(r"\{'id':(\d+),'lat':([\d.\-]+), 'lng':([\d.\-]+), 'card_html': '(.*?)'\},\n", re.DOTALL)
ADDRESS = re.compile(r"^(.*), ([^,]+), ([A-Z]{2}),? (\d{5})$")
ADDRESS_NO_COMMA = re.compile(r"^(.*\.) ([^,]+), ([A-Z]{2}) (\d{5})$")


class MrHeroUSSpider(Spider):
    name = "mr_hero_us"
    item_attributes = {"brand": "Mr. Hero", "brand_wikidata": "Q123341537"}
    start_urls = ["https://mrhero.com/locations/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for ref, lat, lon, card_html in LOCATION.findall(response.text):
            card = Selector(text=card_html)
            item = Feature()
            item["ref"] = ref
            item["lat"] = lat
            item["lon"] = lon
            if match := ADDRESS.match(card.css(".lc-title-1::text").get()) or ADDRESS_NO_COMMA.match(
                card.css(".lc-title-1::text").get()
            ):
                item["street_address"] = match.group(1)
                item["city"] = match.group(2)
                item["state"] = match.group(3)
                item["postcode"] = match.group(4)
            item["phone"] = card.css('a[href^="tel:"]::text').get()
            oh = OpeningHours()
            oh.add_ranges_from_string(
                " ".join(
                    text
                    for text in card.css(".lc-body .col-sm-auto:first-child p::text").getall()
                    if "hiring" not in text
                )
            )
            item["opening_hours"] = oh
            apply_category(Categories.FAST_FOOD, item)
            yield item
