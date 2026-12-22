from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.items import Feature

COUNTRIES = {"49": "DE", "43": "AT", "351": "PT", "34": "ES"}


class BlockHouseSpider(Spider):
    name = "block_house"
    item_attributes = {"brand": "BLOCK HOUSE", "brand_wikidata": "Q320430"}
    start_urls = ["https://www.block-house.de/restaurants/"]

    def parse(self, response, **kwargs):
        for location in response.css(".restaurant-entry"):
            item = Feature()
            item["ref"] = location.attrib["data-uid"]
            item["lat"] = location.attrib["data-lat"]
            item["lon"] = location.attrib["data-long"]
            item["addr_full"] = location.css(".restaurant-content p::text").get()
            item["phone"] = location.css("a.phone::attr(href)").get()
            for prefix, country in COUNTRIES.items():
                if item["phone"].startswith(f"tel:+{prefix}"):
                    item["country"] = country
            if website := location.css("a.button::attr(href)").get():
                item["website"] = response.urljoin(website)
            apply_category(Categories.RESTAURANT, item)
            yield item
