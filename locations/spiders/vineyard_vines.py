import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class VineyardVinesSpider(Spider):
    name = "vineyard_vines"
    item_attributes = {"brand": "Vineyard Vines", "brand_wikidata": "Q7932495"}
    start_urls = ["https://www.vineyardvines.com/stores"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        start = response.text.index("[", response.text.index('"allStores":'))
        groups, _ = json.JSONDecoder().raw_decode(response.text, start)
        for group in groups:
            for store in (group["ours"] or []) + (group["outlets"] or []):
                store.pop("name")
                item = DictParser.parse(store)
                item["street_address"] = merge_address_lines([store["address1"], store["address2"]])
                item["website"] = f"https://www.vineyardvines.com/stores/{store['ID']}"
                if store["stateCode"] == "Bermuda":
                    item["state"] = None
                    item["country"] = "BM"
                else:
                    item["country"] = "US"
                oh = OpeningHours()
                for value in re.findall(r'datetime="([^"]+)"', store["storeHours"]):
                    if match := re.match(r"([A-Za-z,]+?)\s*(\d+:\d+)-(\d+:\d+)$", value):
                        for token in match.group(1).split(","):
                            if day := sanitise_day(token):
                                oh.add_range(day, match.group(2), match.group(3))
                    else:
                        for token in value.split(","):
                            if day := sanitise_day(token):
                                oh.set_closed(day)
                item["opening_hours"] = oh
                apply_category(Categories.SHOP_CLOTHES, item)
                yield item
