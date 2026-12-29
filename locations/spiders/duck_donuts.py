import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response
from scrapy.selector import SelectorList

from locations.categories import Categories, apply_category
from locations.items import Feature


class DuckDonutsSpider(Spider):
    name = "duck_donuts"
    item_attributes = {"brand": "Duck Donuts", "brand_wikidata": "Q54958282"}
    allowed_domains = ["www.duckdonuts.com"]
    start_urls = ["https://www.duckdonuts.com/locations/international-locations"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for card in response.css("div[class*='LocationCards_card__']"):
            # Streamed cards have placeholders pointing to content later in the page.
            if placeholders := card.css("template::attr(id)").getall():
                card = SelectorList()
                for placeholder in placeholders:
                    card.extend(response.xpath("//div[@hidden][@id=$id]", id=placeholder.replace("P:", "S:")))
            heading = card.css("[class*='card_vendor']::text").get()
            lines = card.css("[class*='card_location'] div::text").getall()
            if not heading or len(lines) < 2:
                continue
            city = lines[1].split(",")[0]
            postcode = None
            if match := re.match(r"^(.*?)\s+(\d{4,7}|[A-Z]{1,2}\d[A-Z\d]?\s\d[A-Z]{2})$", city):
                city, postcode = match.groups()
            item = Feature(
                {
                    "branch": heading.partition(" - ")[2],
                    "ref": re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-"),
                    "street_address": lines[0],
                    "city": city,
                    "postcode": postcode,
                    "country": heading.partition(" - ")[0],
                    "phone": card.css("a[href^='tel:']::attr(href)").get(),
                }
            )
            apply_category(Categories.FAST_FOOD, item)
            yield item
