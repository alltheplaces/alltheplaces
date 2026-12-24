from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature


class SpartanSpider(Spider):
    name = "spartan"
    item_attributes = {"brand": "Spartan", "brand_wikidata": "Q25467338"}
    start_urls = ["https://spartan.ro/restaurante/"]

    def parse(self, response, **kwargs):
        for store in response.css("div.spartan-item"):
            item = Feature()
            item["lat"], item["lon"] = store.attrib["data-map"].split(",")
            item["branch"] = store.css("strong::text").get().removeprefix("Spartan ")
            item["ref"] = item["branch"]
            item["city"] = store.css("b::text").get()
            item["street_address"] = store.css("p::text").get().removesuffix(f", {item['city']}")
            item["phone"] = store.css('a[href^="tel:"]::text').get()
            apply_category(Categories.FAST_FOOD, item)
            yield item
