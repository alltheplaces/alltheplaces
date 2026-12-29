import json
import re
from typing import Any

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class BauhausNordicsSpider(scrapy.Spider):
    name = "bauhaus_nordics"
    item_attributes = {"brand": "Bauhaus", "brand_wikidata": "Q672043"}

    start_urls = [
        "https://www.bauhaus.dk/varehus",
        "https://www.bauhaus.se/varuhus",
        "https://www.bauhaus.fi/myymalat",
        "https://www.bauhaus.ee/kauplused",
        "https://www.bauhaus.is/verslanir",
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        if "stores: {" in response.text:
            start = response.text.index("stores: {") + len("stores: ")
            stores_by_id, _ = json.JSONDecoder().raw_decode(response.text[start:])
            stores_data = list(stores_by_id.values())
        else:
            chunks = re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', response.text, re.S)
            payload = "".join(json.loads(chunk) for chunk in chunks)
            start = payload.index('"stores":[') + len('"stores":')
            stores_data, _ = json.JSONDecoder().raw_decode(payload[start:])

        for store_data in stores_data:
            store_data["street_address"] = store_data.pop("address")
            item = DictParser.parse(store_data)
            item["ref"] = store_data["entity_id"]
            item["branch"] = item.pop("name")
            item["country"] = store_data["country_id"]
            item["website"] = f'{response.url}/{store_data["link"]}'
            item["opening_hours"] = self.parse_hours(store_data.get("opening_hours"))
            apply_category(Categories.SHOP_DOITYOURSELF, item)
            yield item

    def parse_hours(self, hours_data: list[dict] | None) -> OpeningHours:
        oh = OpeningHours()
        for day_item in hours_data or []:
            oh.add_range(day_item["weekday"].title(), day_item["opens_at"], day_item["closes_at"])
        return oh
