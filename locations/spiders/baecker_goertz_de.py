from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature


class BaeckerGoertzDESpider(Spider):
    name = "baecker_goertz_de"
    item_attributes = {"brand": "Bäcker Görtz", "brand_wikidata": "Q97572517"}
    start_urls = ["https://www.baeckergoertz.de/filialen/"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        for store in response.css("li.eineFiliale"):
            item = Feature()
            item["ref"] = store.attrib["id"].removeprefix("detfil")
            item["lat"] = store.attrib["data-breitengrad"]
            item["lon"] = store.attrib["data-laengengrad"]
            item["branch"] = store.css("h4::text").get().strip()
            address = store.xpath("./text()[normalize-space()]").get().strip()
            item["street_address"], postcode_city = address.rsplit(" / ", 1)
            item["postcode"], item["city"] = postcode_city.split(" ", 1)
            item["phone"] = store.css("p::text").get()
            item["opening_hours"] = OpeningHours()
            for row in store.css("tr"):
                day, times = row.css("th::text, td::text").getall()
                start, end = times.removesuffix(" Uhr").split(" - ")
                if day == "Sonn- und Feiertag":
                    day = "Sonntag"
                item["opening_hours"].add_range(DAYS_DE[day], start, end)
            apply_category(Categories.SHOP_BAKERY, item)
            yield item
