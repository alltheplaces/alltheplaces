from scrapy import Spider

from locations.categories import Categories, Vending, add_vending, apply_category
from locations.items import Feature


class DashiDorakuJPSpider(Spider):
    name = "dashi_doraku_jp"
    item_attributes = {"brand": "だし道楽"}
    start_urls = ["https://dashidouraku.com/machine/"]

    def parse(self, response):
        yield from response.follow_all(css="a[href*='/arealist/']", callback=self.parse_area)

    def parse_area(self, response):
        for machine in response.css("dl:has(.addr)"):
            item = Feature()
            item["ref"] = machine.css(".gmap-link a::attr(href)").get()
            item["located_in"] = machine.css("dt::text").get()
            item["addr_full"] = machine.css(".addr::text").get()
            item["image"] = machine.css("article img::attr(src)").get()
            apply_category(Categories.VENDING_MACHINE, item)
            add_vending(Vending.FOOD, item)
            yield item
