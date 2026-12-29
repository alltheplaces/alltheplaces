from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.pipelines.address_clean_up import clean_address


class KrispyKremeMXSpider(Spider):
    name = "krispy_kreme_mx"
    item_attributes = {"brand": "Krispy Kreme", "brand_wikidata": "Q1192805"}
    start_urls = ["https://www.krispykreme.mx/directorio-tiendas/"]
    no_refs = True

    def parse(self, response):
        locations = response.xpath('//tbody[@id="myTable"]/tr')
        for index in range(0, len(locations)):
            item = {}
            item["addr_full"] = clean_address(locations[index].xpath("./td[2]/text()").get())
            if phone := locations[index].xpath("./a/text()").get():
                item["phone"] = phone

            apply_category(Categories.FAST_FOOD, item)
            yield Feature(**item)
