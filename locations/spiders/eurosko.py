from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_EN, OpeningHours
from locations.items import Feature


class EuroskoSpider(Spider):
    name = "eurosko"
    item_attributes = {"brand": "Eurosko", "brand_wikidata": "Q11968121"}
    start_urls = ["https://www.eurosko.com/no/butikker", "https://www.eurosko.com/sv/butiker"]

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        data = chompjs.parse_js_object(response.text[response.text.find("window.INITIAL_DATA") :])
        for store in data["page"]["stores"]:
            if not store["name"].lower().startswith("eurosko"):
                continue
            item = DictParser.parse(store)
            item["ref"] = store["storeKey"]
            item["branch"] = item.pop("name")[len("Eurosko ") :]
            item["street_address"] = item.pop("street")
            item["country"] = "NO" if "/no/" in response.url else "SE"

            oh = OpeningHours()
            for rule in store["openingHours"]:
                day = DAYS_EN[rule["day"]]
                if "open" in rule:
                    oh.add_range(day, rule["open"], rule["close"], time_format="%H:%M:%S")
                else:
                    oh.set_closed(day)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_SHOES, item)
            yield item
