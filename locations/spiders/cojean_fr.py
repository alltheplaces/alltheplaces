from typing import Iterable

import scrapy
from scrapy.http import JsonResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature


class CojeanFRSpider(scrapy.Spider):
    name = "cojean_fr"
    item_attributes = {"brand": "Cojean", "brand_wikidata": "Q2981929"}
    allowed_domains = ["cojean.cdn.prismic.io"]

    async def start(self) -> Iterable[scrapy.Request]:
        yield scrapy.Request("https://cojean.cdn.prismic.io/api/v2", callback=self.parse_api)

    def parse_api(self, response: JsonResponse) -> Iterable[scrapy.Request]:
        ref = response.json()["refs"][0]["ref"]
        yield scrapy.Request(
            f"https://cojean.cdn.prismic.io/api/v2/documents/search?ref={ref}"
            "&q=%5B%5Bat(document.type%2C%22store%22)%5D%5D&pageSize=100",
            callback=self.parse,
        )

    def parse(self, response: JsonResponse) -> Iterable[Feature | scrapy.Request]:
        for result in response.json()["results"]:
            store = result["data"]
            item = Feature()
            item["ref"] = result["id"]
            title = store["title"][0]["text"]
            if title.startswith("Cojean"):
                item["branch"] = title.removeprefix("Cojean").strip()
            else:
                item["name"] = title
            item["street_address"] = store["address"]
            item["city"] = store["city"]
            item["postcode"] = store["zip"]
            item["lat"] = store["localisation"]["latitude"]
            item["lon"] = store["localisation"]["longitude"]
            item["phone"] = store["tel"]
            item["email"] = store["email"]
            item["website"] = (
                f"https://www.cojean.fr/restaurants/{store['city'].lower().replace(' ', '-')}/{result['uid']}/"
            )

            oh = OpeningHours()
            for entry in store["opening"]:
                oh.add_range(sanitise_day(entry["day"], DAYS_FR), entry["from"], entry["to"])
            item["opening_hours"] = oh

            apply_category(Categories.FAST_FOOD, item)
            yield item

        if response.json()["next_page"]:
            yield scrapy.Request(response.json()["next_page"], callback=self.parse)
