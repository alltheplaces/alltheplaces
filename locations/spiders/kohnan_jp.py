import json
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature

FLAGS = {
    "授乳室": "baby_feeding=room",
    "Free WiFi": Extras.WIFI,
    "免税サービス": Extras.DUTY_FREE,
    "商品配送サービス": Extras.DELIVERY,
    "レンタル工具": "rental",
    "自転車簡易修理・調整": "service:bicycle:repair",
}


class KohnanJPSpider(Spider):
    name = "kohnan_jp"
    item_attributes = {"brand": "コーナン", "brand_wikidata": "Q11303403", "name": "コーナン"}
    start_urls = ["https://map.hc-kohnan.com/shop"]

    def parse(self, response: Response) -> Iterable[Feature]:
        for store in response.xpath("//@data-store").getall():
            store = json.loads(store)
            # コーナンPRO and CAMP are other concepts
            if store["hpStoreType"] != "コーナン" or json.loads(store["open_info"])["status"] != "OPEN":
                continue
            item = DictParser.parse(store["coors"])
            item["ref"] = store["store_code"]
            item["branch"] = store["store_name"].removeprefix("コーナン ").removesuffix("店")
            item["phone"] = store["phone"]
            item["postcode"] = store["address"]["postalCode"]
            item["state"] = store["address"]["administrativeArea"]
            item["addr_full"] = store["address"]["addressLines"][0]
            item["website"] = f"https://map.hc-kohnan.com/shop/{store['slug']}"
            item["opening_hours"] = OpeningHours()
            for period in store["regular_hours"]["periods"]:
                item["opening_hours"].add_range(period["openDay"], period["openTime"], period["closeTime"])
            for flag in store["hpFacilities"] + store["hpServices"]:
                if tag := FLAGS.get(flag):
                    apply_yes_no(tag, item, True)
            apply_category(Categories.SHOP_DOITYOURSELF, item)
            yield item
