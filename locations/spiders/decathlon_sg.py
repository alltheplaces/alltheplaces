from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser


class DecathlonSGSpider(Spider):
    name = "decathlon_sg"
    item_attributes = {"brand": "Decathlon", "brand_wikidata": "Q509349"}
    start_urls = ["https://www.decathlon.sg/api/store-setting?countryCode=SG"]

    def parse(self, response, **kwargs):
        for store in response.json():
            store.update(store.pop("address"))
            item = DictParser.parse(store)
            apply_category(Categories.SHOP_SPORTS, item)
            yield item
