import scrapy

from locations.categories import Categories
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class DecathlonSGSpider(scrapy.Spider):
    name = "decathlon_sg"
    item_attributes = {"brand": "Decathlon", "brand_wikidata": "Q509349", "extras": Categories.SHOP_SPORTS.value}
    start_urls = [
        "https://www.decathlon.sg/api/store-setting?countryCode=SG",
    ]

    def parse(self, response, **kwargs):
        for store in response.json():
            store.update(store.pop("address"))
            item = DictParser.parse(store)
            item["street_address"] = item.pop("street", None)
            item["opening_hours"] = OpeningHours()
            for hours in store["workingHours"]:
                if hours["open"] and hours["close"]:
                    item["opening_hours"].add_range(DAYS[hours["day"] - 1], hours["open"], hours["close"])
            yield item
