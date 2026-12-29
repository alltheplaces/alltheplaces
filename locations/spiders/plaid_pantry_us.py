import re

import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class PlaidPantryUSSpider(scrapy.Spider):
    name = "plaid_pantry_us"
    item_attributes = {"brand": "Plaid Pantry", "brand_wikidata": "Q7200591"}
    start_urls = ["https://www.plaidpantry.com/store-locator/"]

    def parse(self, response, **kwargs):
        for block in response.text.split("var location = new Array();")[1:]:
            fields = re.findall(r"location\.push\('([^']*)'\);", block)
            lat, lon = re.search(r"location\.push\(\[([\d.-]+),\s*([\d.-]+)\]\);", block).groups()
            item = DictParser.parse(
                {
                    "name": fields[0],
                    "address": fields[1],
                    "phone": fields[3],
                    "lat": lat,
                    "lon": lon,
                    "ref": fields[4],
                    "website": fields[5],
                }
            )
            item["branch"] = item.pop("name")
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item
