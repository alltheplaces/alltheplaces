from scrapy import Spider

from locations.categories import Extras, apply_yes_no
from locations.dict_parser import DictParser


class ArcticCircleUSSpider(Spider):
    name = "arctic_circle_us"
    item_attributes = {"brand": "Arctic Circle", "brand_wikidata": "Q4787501"}
    start_urls = ["https://media.acburger.com/api/locations/json"]

    def parse(self, response, **kwargs):
        for store in response.json():
            if store["published"] != "1":
                continue

            store["ref"] = store.pop("store")
            store["street_address"] = store.pop("address")

            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            apply_yes_no(Extras.KIDS_AREA, item, store["play_zone"] == "1")
            apply_yes_no(
                Extras.DELIVERY, item, store["status_on"] == "1" and store["status_msg"] == "Now Offering Delivery!"
            )
            yield item
