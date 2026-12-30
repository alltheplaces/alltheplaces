import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature


class JerniaNOSpider(Spider):
    name = "jernia_no"
    item_attributes = {"brand": "Jernia", "brand_wikidata": "Q19376254"}
    start_urls = ["https://www.jernia.no/butikker"]

    def prep(self, data):
        if isinstance(data, dict):
            return {k: self.prep(data[k]) for k in data.keys()}

        if isinstance(data, list):
            if len(data) == 2 and isinstance(data[0], int):
                return self.prep(data[1])

            return [self.prep(item) for item in data]

        return data

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        props = json.loads(response.xpath("//astro-island[contains(@opts, 'StoreFinderPage')]/@props").get())
        for store in self.prep(props)["page"]["stores"]:
            if store["isOnlineStore"]:
                continue
            item = DictParser.parse(store)
            item["branch"] = item.pop("name").removeprefix("Jernia ")
            item["street_address"] = item.pop("street")
            if item.get("housenumber"):
                item["street_address"] = f"{item['street_address']} {item.pop('housenumber')}"
            if item.get("city"):
                item["city"] = item["city"].title()
            item["phone"] = re.sub(r"\s{2,}", "; ", item["phone"])

            oh = OpeningHours()
            for day in DAYS_FULL:
                day_hours = store["openingHours"][day.lower()]
                if day_hours is None or day_hours["from"] == day_hours["to"]:
                    oh.set_closed(day)
                else:
                    oh.add_range(
                        day,
                        f"{day_hours['from']['hours']:02d}:{day_hours['from']['minutes']:02d}",
                        f"{day_hours['to']['hours']:02d}:{day_hours['to']['minutes']:02d}",
                    )
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_HARDWARE, item)
            yield item
