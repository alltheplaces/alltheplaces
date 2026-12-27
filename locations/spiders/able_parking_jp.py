from typing import Any

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

PAGE_SIZE = 100


class AbleParkingJPSpider(Spider):
    name = "able_parking_jp"
    item_attributes = {"brand": "エイブルパーキング", "brand_wikidata": "Q135286679"}
    start_urls = [f"https://map.ableparking.co.jp/abp/api/proxy2/shop/list?limit={PAGE_SIZE}&offset=0"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        data = response.json()
        if data["count"]["offset"] == 0:
            for offset in range(PAGE_SIZE, data["count"]["total"], PAGE_SIZE):
                yield Request(
                    url=f"https://map.ableparking.co.jp/abp/api/proxy2/shop/list?limit={PAGE_SIZE}&offset={offset}",
                    callback=self.parse,
                )
        for record in data["items"]:
            item = Feature()
            item["ref"] = record["code"]
            item["branch"] = record["name"].removeprefix("エイブルパーキング")
            item["lat"] = record["coord"]["lat"]
            item["lon"] = record["coord"]["lon"]
            item["street_address"] = record["address_name"]
            item["postcode"] = record["postal_code"]
            item["country"] = "JP"
            item["website"] = f"https://map.ableparking.co.jp/abp/spot/detail?code={record['code']}"
            category_codes = [category["code"] for category in record.get("categories", [])]
            if "04" in category_codes:
                apply_category(Categories.BICYCLE_PARKING, item)
            else:
                apply_category(Categories.PARKING, item)
            yield item
