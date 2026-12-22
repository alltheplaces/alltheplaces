from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class JinyaRamenBarSpider(Spider):
    name = "jinya_ramen_bar"
    item_attributes = {"brand": "JINYA Ramen Bar", "brand_wikidata": "Q16997755"}
    start_urls = ["https://www.jinyaramenbar.com/locations/"]

    def parse(self, response: TextResponse, **kwargs):
        for location in response.css("#location_list .loc_block"):
            item = Feature()
            item["ref"] = location.attrib["id"]
            item["branch"] = location.css(".name h2::text").get().strip()
            button = location.css(".address_view")
            item["lat"] = button.attrib["data-lat"]
            item["lon"] = button.attrib["data-lng"]
            item["addr_full"] = " ".join(button.xpath("./text()").getall()).strip()
            yield response.follow(
                location.css('a[href*="/locations/"]::attr(href)').get(),
                callback=self.parse_location,
                meta={"item": item},
            )

    def parse_location(self, response: TextResponse, **kwargs):
        item = response.meta["item"]
        item["website"] = response.url
        item["phone"] = response.css('a[href^="tel:"]::text').get()
        item["opening_hours"] = OpeningHours()
        for rule in response.css(".all_hours:not(.happy_hour)::text").getall():
            if rule.strip():
                item["opening_hours"].add_ranges_from_string(rule.strip())
        apply_category(Categories.RESTAURANT, item)
        yield item
