import json

from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class BaazarKolkataINSpider(Spider):
    name = "baazar_kolkata_in"
    item_attributes = {"brand": "Baazar Kolkata", "brand_wikidata": "Q142448934"}
    start_urls = ["https://baazarkolkata.com/store-locator/"]

    def parse(self, response, **kwargs):
        stores = json.loads(
            response.xpath("//script[contains(text(), 'var BKSL')]/text()").re_first(r"var BKSL = (\{.*\});")
        )["stores"]
        for store in stores:
            item = DictParser.parse(store)
            item.pop("name")
            item["addr_full"] = store["full_address"]
            oh = OpeningHours()
            oh.add_days_range(DAYS, *store["timing"].split(" - "), time_format="%I:%M %p")
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
