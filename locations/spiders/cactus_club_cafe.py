from chompjs import parse_js_object
from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class CactusClubCafeSpider(Spider):
    name = "cactus_club_cafe"
    item_attributes = {"brand": "Cactus Club Cafe", "brand_wikidata": "Q5016149"}
    start_urls = ["https://www.cactusclubcafe.com/locations/"]

    def parse(self, response):
        config = parse_js_object(
            response.xpath('//script[contains(text(), "var culConfig = ")]/text()')
            .get()
            .split("var culConfig = ", 1)[1]
        )
        for location in config["locations"]:
            if location["badge"] == "coming soon":
                continue
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            item["street_address"] = location["address"]["line0"]
            item["website"] = location["context_urls"]["locations-list"]
            apply_category(Categories.RESTAURANT, item)
            yield item
