import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature

TOKYO_SHOES = {"brand": "東京靴流通センター", "brand_wikidata": "Q11318515"}
BRANDS = {
    "東京靴流通センター": TOKYO_SHOES,
    "TOKYO SHOES RETAILING CENTER": TOKYO_SHOES,
    "シュープラザ": {"brand": "シュープラザ", "brand_wikidata": "Q93623215"},
    "靴チヨダ": {"brand": "靴チヨダ", "name": "靴チヨダ"},
    "チヨダ はきごこち": {"brand": "チヨダ はきごこち", "name": "チヨダ はきごこち"},
    "クローバーリーフ": {"brand": "クローバーリーフ", "name": "クローバーリーフ"},
    "エスピーシー": {"brand": "エスピーシー", "name": "エスピーシー"},
    "ナトゥーラ": {"brand": "ナトゥーラ", "name": "ナトゥーラ"},
    "ヴィフヴィフ": {"brand": "ヴィフヴィフ", "name": "ヴィフヴィフ"},
    "クリピエ": {"brand": "クリピエ", "name": "クリピエ"},
}


class ChiyodaJPSpider(Spider):
    name = "chiyoda_jp"
    allowed_domains = ["stores.chiyodagrp.co.jp"]
    start_urls = ["https://stores.chiyodagrp.co.jp/"]

    def prep(self, data: Any) -> Any:
        # Astro serialises each value as [type, value]
        if isinstance(data, dict):
            return {key: self.prep(value) for key, value in data.items()}
        if isinstance(data, list):
            if len(data) == 2 and isinstance(data[0], int):
                return self.prep(data[1])
            return [self.prep(value) for value in data]
        return data

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        props = json.loads(response.xpath("//astro-island/@props").get())
        for store in self.prep(props)["stores"]:
            gmb_location = store["store"]["gmbLocation"]["location"]
            if gmb_location["openInfo"]["status"] == "CLOSED_PERMANENTLY":
                continue
            location = store["defaultParam"]
            item = Feature()
            item["ref"] = location["BrandCode"]
            item["lat"] = location["Latitude"]
            item["lon"] = location["Longitude"]
            item["postcode"] = location["PostalCode"]
            item["state"] = location["AddressRegion"]
            item["city"] = gmb_location["storefrontAddress"]["municipality"]
            item["street_address"] = gmb_location["storefrontAddress"]["streetAddress"]
            item["phone"] = location["Telephone"]
            item["website"] = location["URL"]

            for prefix, brand in BRANDS.items():
                if location["LocationName"].startswith(prefix):
                    item.update(brand)
                    item["branch"] = location["LocationName"].removeprefix(prefix)
                    break
            else:
                self.logger.error("Unknown brand: {}".format(location["LocationName"]))

            item["opening_hours"] = OpeningHours()
            for period in gmb_location["regularHours"]["periods"]:
                item["opening_hours"].add_range(
                    period["openDay"],
                    "{:02}:{:02}".format(period["openTime"].get("hours", 0), period["openTime"].get("minutes", 0)),
                    "{:02}:{:02}".format(period["closeTime"].get("hours", 0), period["closeTime"].get("minutes", 0)),
                )

            apply_category(Categories.SHOP_SHOES, item)
            yield item
