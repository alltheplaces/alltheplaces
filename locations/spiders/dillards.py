from typing import Iterable

import chompjs
from scrapy.http import Response
from scrapy.spiders import Spider

from locations.dict_parser import DictParser
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class DillardsSpider(Spider):
    name = "dillards"
    item_attributes = {"brand": "Dillard's", "brand_wikidata": "Q844805"}
    start_urls = ["https://www.dillards.com/stores/all"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response: Response) -> Iterable[Feature]:
        raw_text = response.xpath("//*[contains(text(),'storesDetail')]/text()").get()
        if not raw_text:
            return
        try:
            json_data = DictParser.get_nested_key(chompjs.parse_js_object(raw_text), "stores")
            for state in json_data:
                for store in state.get("storesDetail"):
                    item = DictParser.parse(store)
                    item["branch"] = item.pop("name")
                    item["website"] = (
                        f'https://www.dillards.com/stores/{store["state"]}/{"-".join([store["storeName"].lower().replace(" ","-"),store["city"].lower().replace(" ","-")])}/0362'
                    )
                yield item
        except:
            pass
