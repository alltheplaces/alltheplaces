from typing import Any, Iterable
from urllib.parse import quote

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class ShareteaSpider(Spider):
    name = "sharetea"
    item_attributes = {"brand": "Sharetea", "brand_wikidata": "Q64827032"}
    start_urls = ["https://sharetea-squarespace-stores-lovat.vercel.app/api/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for key, country in [("stores_US", "US"), ("stores_Canada", "CA")]:
            for location in response.json()[key].values():
                item = Feature()
                item["ref"] = location["storeName"]
                item["addr_full"] = location["Address"]
                item["country"] = country
                item["phone"] = location["Phone Number"]
                item["lat"] = location["lat"]
                item["lon"] = location["lon"]
                item["website"] = "https://www.1992sharetea.com/local-store?storeName={}".format(
                    quote(location["storeName"])
                )
                oh = OpeningHours()
                oh.add_ranges_from_string(location["Operation Time"])
                item["opening_hours"] = oh
                apply_category(Categories.CAFE, item)
                yield item
