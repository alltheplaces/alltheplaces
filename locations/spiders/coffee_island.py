import re
from typing import Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature

REGION_COUNTRIES = {
    "amman": "JO",
    "bucharest": "RO",
    "cairo": "EG",
    "gurugram": "IN",
    "hyderabad": "IN",
    "larnaca": "CY",
    "limassol": "CY",
    "london": "GB",
    "madrid": "ES",
    "mumbai": "IN",
    "new-delhi": "IN",
    "nicosia": "CY",
    "paphos": "CY",
    "paris": "FR",
    "pune": "IN",
    "pyramids-of-giza": "EG",
    "toronto": "CA",
    "yverdon": "CH",
    "erbil": "IQ",
}


class CoffeeIslandSpider(CrawlSpider):
    name = "coffee_island"
    item_attributes = {"brand": "Coffee Island", "brand_wikidata": "Q60867333"}
    no_refs = True  # not all locations have an id
    allowed_domains = ["www.coffeeisland.gr"]
    start_urls = ["https://www.coffeeisland.gr/stores/index"]
    rules = (Rule(LinkExtractor(allow=r"stores/index/\d+-"), callback="parse_region"),)

    def parse_region(self, response: Response) -> Iterable[Feature]:
        region_slug = re.search(r"stores/index/\d+-(.+)$", response.url).group(1)
        for store in response.css("div.popup-store-link"):
            item = Feature()
            item["lat"] = store.attrib["data-latitude"]
            item["lon"] = store.attrib["data-longitude"]
            link = store.css('a[href*="catalog/view/"]::attr(href)').get()
            if link is not None:
                item["ref"] = re.search(r"catalog/view/(\d+)-", link).group(1)
                item["website"] = link
                branch = store.css('a[href*="catalog/view/"]::text').get().strip()
            else:
                branch = store.css("div.font-weight-600::text").get().strip()
            if ", " in branch:
                item["branch"] = branch.split(", ", 1)[1]
            for text in store.css("p::text").getall():
                text = text.strip()
                if not text or text.startswith("Ωράριο"):
                    continue
                if re.fullmatch(r"[\d+ ]+", text):
                    item["phone"] = text
                elif "street_address" not in item and "addr_full" not in item:
                    parts = text.rsplit(", ", 2)
                    if len(parts) == 3 and parts[2].isdigit():
                        item["street_address"], item["city"], item["postcode"] = parts
                    else:
                        item["addr_full"] = text
            item["country"] = REGION_COUNTRIES.get(region_slug, "GR")
            apply_category(Categories.CAFE, item)
            yield item
