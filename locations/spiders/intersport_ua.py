import json
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class IntersportUASpider(Spider):
    name = "intersport_ua"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://intersport.ua/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        for store in data["props"]["initialState"]["stores"]["stores"]:
            item = Feature()
            item["ref"] = str(store["id"])
            item["addr_full"] = store["address"]
            item["city"] = store["city"]["name"]
            item["state"] = store["city"]["regionName"]
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
            if store["phones"] != "-//-":
                item["phone"] = store["phones"]
            item["email"] = store["email"]
            if "Outlet" in store["title"]:
                item["name"] = "Intersport Outlet"

            item["opening_hours"] = OpeningHours()
            for day, times in zip(DAYS, store["schedule"]):
                if times:
                    item["opening_hours"].add_ranges_from_string(f"{day} {times.replace('–', '-')}")

            apply_category(Categories.SHOP_SPORTS, item)
            yield item
