import json
import re

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class LAndLHawaiianBarbecueUSSpider(Spider):
    name = "l_and_l_hawaiian_barbecue_us"
    item_attributes = {"brand": "L&L Hawaiian Barbecue", "brand_wikidata": "Q6455441"}
    start_urls = ["https://www.hawaiianbarbecue.com/locations"]

    def parse(self, response):
        json_data = json.loads(
            re.search(
                r"locations\":\s*(\[.+?\])}\]}\]\]",
                response.xpath('//*[contains(text(),"address")]/text()').get().replace("\\", ""),
            ).group(1)
        )
        for restaurant in json_data:
            item = DictParser.parse(restaurant)
            item["ref"] = restaurant["uid"]
            item["website"] = response.urljoin(restaurant["href"])
            item["branch"] = item.pop("name")
            item["name"] = self.item_attributes["brand"]
            apply_category(Categories.FAST_FOOD, item)
            yield item
