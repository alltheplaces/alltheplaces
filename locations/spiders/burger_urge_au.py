import re

import chompjs
from scrapy import Selector, Spider

from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class BurgerUrgeAUSpider(Spider):
    name = "burger_urge_au"
    item_attributes = {"brand": "Burger Urge", "brand_wikidata": "Q19589751"}
    allowed_domains = ["burgerurge.com.au"]
    start_urls = ["https://burgerurge.com.au/locations/"]

    def parse(self, response):
        map_data = chompjs.parse_js_object(response.xpath('//script[contains(text(), "var mapData")]/text()').get())
        for store in map_data["stores"]:
            store["address"] = re.sub(
                r"^NOW OPEN!\W*", "", " ".join(Selector(text=store["address"]).xpath("//text()").getall())
            )
            item = DictParser.parse(store)
            item["ref"] = store["pickup"].split("location=", 1)[1].split("&", 1)[0]
            item["branch"] = item.pop("name").removesuffix(" - NOW OPEN!")
            item["website"] = store["link"]
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(
                " ".join(Selector(text=store["hours"]).xpath("//text()").getall())
            )
            yield item
