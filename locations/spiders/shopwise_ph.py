import json
from typing import Any

from requests import Response
from scrapy import Spider

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class ShopwisePHSpider(Spider):
    name = "shopwise_ph"
    item_attributes = {"brand": "Shopwise", "brand_wikidata": "Q118674375"}
    start_urls = ["https://shopwise.com.ph/our-stores"]
    requires_proxy = True

    def parse(self, response: Response, **kwargs: Any) -> Any:
        script = next(script for script in response.xpath("//script/text()").getall() if '\\"stores\\":[' in script)
        payload = json.loads(script.removeprefix("self.__next_f.push(").removesuffix(")"))[1]
        stores, _ = json.JSONDecoder().raw_decode(payload[payload.index('"stores":[') + len('"stores":') :])

        for store in stores:
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            if "/" in store["hours"]:
                self.logger.warning("Ambiguous opening hours for %s: %s", store["id"], store["hours"])
            else:
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string("Mo-Su: " + store["hours"])
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
