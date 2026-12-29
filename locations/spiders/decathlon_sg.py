from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours


class DecathlonSGSpider(Spider):
    name = "decathlon_sg"
    item_attributes = {"brand": "Decathlon", "brand_wikidata": "Q509349"}
    start_urls = ["https://www.decathlon.sg/api/store-setting?countryCode=SG"]

    def parse(self, response, **kwargs):
        for store in response.json():
            store.update(store.pop("address"))
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            item["street_address"] = item.pop("street", None)
            item["opening_hours"] = OpeningHours()
            for hours in store["workingHours"]:
                if hours["open"] and hours["close"]:
                    item["opening_hours"].add_range(DAYS[hours["day"] - 1], hours["open"], hours["close"])
            apply_category(Categories.SHOP_SPORTS, item)
            yield item
