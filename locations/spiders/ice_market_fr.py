import json
import re
from typing import Any, Iterable

from scrapy import Request, Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, Vending, add_vending, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class IceMarketFRSpider(Spider):
    name = "ice_market_fr"
    item_attributes = {"brand": "ICE MARKET", "operator": "ICE MARKET"}
    start_urls = ["https://icemarket.fr/wp-json/wp/v2/wpsl_stores?per_page=100"]

    def parse(self, response: JsonRequest, **kwargs: Any) -> Any:
        for store in response.json():
            yield Request(store["link"], callback=self.parse_store)
        total_pages = int(response.headers.get("X-WP-TotalPages", b"1").decode())
        for page in range(2, total_pages + 1):
            yield JsonRequest(f"{response.url}&page={page}")

    def parse_store(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        location = json.loads(re.search(r'"locations":(\[[^\]]*\])', response.text).group(1))[0]
        item = Feature()
        item["ref"] = str(location["id"])
        item["name"] = location["store"]
        item["lat"] = location["lat"]
        item["lon"] = location["lng"]
        item["street_address"] = merge_address_lines([location["address"], location["address2"]])
        postcode = location["zip"]
        city = location["city"]
        if match := re.match(r"^(\d{5})\s+(.+)$", city):
            postcode = postcode or match.group(1)
            city = match.group(2)
        item["postcode"] = postcode
        item["city"] = city
        item["country"] = location["country"]
        item["website"] = response.url
        oh = OpeningHours()
        oh.add_days_range(DAYS, "00:00", "23:59")
        item["opening_hours"] = oh
        apply_category(Categories.VENDING_MACHINE, item)
        add_vending(Vending.ICE_CUBES, item)
        yield item
