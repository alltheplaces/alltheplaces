from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.spiders.carrefour_fr import parse_brand_and_category_from_mapping


class CarrefourTWSpider(Spider):
    name = "carrefour_tw"
    start_urls = ["https://www.uni-prosperity.com.tw/console/api/v1/stores?page_size=all"]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    # The site answers 403 to requests from outside Taiwan.
    requires_proxy = "TW"

    brands = {
        # Hypermarkets
        "量販": {"brand": "萬家福", "brand_wikidata": "Q136774386", "category": Categories.SHOP_SUPERMARKET},
        # Supermarkets
        "超市": {"brand": "樂家康", "brand_wikidata": "Q140398878", "category": Categories.SHOP_SUPERMARKET},
    }

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url=url)

    def parse(self, response):
        for location in response.json()["data"]["rows"]:
            if not location["status"]:
                continue
            item = DictParser.parse(location)
            if location["store_type_name"] not in self.brands.keys():
                continue
            item["street_address"] = item.pop("street")
            item["branch"] = item.pop("name")
            parse_brand_and_category_from_mapping(item, location["store_type_name"], self.brands)
            item["phone"] = location["contact_tel"].replace("、", "; ")
            item["website"] = "https://www.uni-prosperity.com.tw/store-info/?store={}".format(location["name"])

            item["opening_hours"] = OpeningHours()
            if location["is24h"]:
                item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
            else:
                for day_name in ["mon", "tue", "wed", "thur", "fri", "sat", "sun"]:
                    if location.get(f"{day_name}_start") and location.get(f"{day_name}_end"):
                        item["opening_hours"].add_range(
                            day_name, location.get(f"{day_name}_start"), location.get(f"{day_name}_end")
                        )
            yield item
