import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_IT, OpeningHours
from locations.items import Feature


class GromSpider(Spider):
    name = "grom"
    item_attributes = {"brand": "Grom", "brand_wikidata": "Q3776892"}
    start_urls = ["https://gromgelato.com/pages/dove-ci-trovi"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        stores = json.JSONDecoder().raw_decode(response.text, response.text.index("stores: [") + 8)[0]
        for store in stores:
            item = Feature()
            item["ref"] = str(store["id"])
            item["lat"] = store["lat"]
            item["lon"] = store["lng"]
            item["addr_full"] = store["address"]
            item["phone"] = store.get("phone")
            item["website"] = response.urljoin(store["url"])
            if "Portogallo" in store["address"] or "(PT)" in store["address"]:
                item["country"] = "PT"
            elif "Francia" in store["address"]:
                item["country"] = "FR"
                item["website"] = response.urljoin(f"/fr{store['url']}")
            elif "Cechia" in store["address"]:
                item["country"] = "CZ"
            elif "Malta" in store["address"]:
                item["country"] = "MT"
            else:
                item["country"] = "IT"
            oh = OpeningHours()
            for entry in store["hours"]:
                if not entry["time"][0].isdigit():
                    continue
                open_time, close_time = entry["time"].split(" – ")
                oh.add_range(DAYS_IT[entry["day"]], open_time, close_time, time_format="%H:%M")
            item["opening_hours"] = oh
            apply_category(Categories.ICE_CREAM, item)
            yield item
