import html
import json
from typing import Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

MARKETS = [
    "https://www.iwc.com/us-en/find-a-store",
    "https://www.iwc.com/ca-en/find-a-store",
    "https://www.iwc.com/eu-de/find-a-store",
    "https://www.iwc.com/eu-fr/find-a-store",
    "https://www.iwc.com/eu-es/find-a-store",
    "https://www.iwc.com/eu-it/find-a-store",
    "https://www.iwc.com/eu-en/find-a-store",
    "https://www.iwc.com/gb-en/find-a-store",
    "https://www.iwc.com/ch-en/find-a-store",
    "https://www.iwc.com/ae-en/find-a-store",
    "https://www.iwc.com/sa-en/find-a-store",
    "https://www.iwc.com/hk-en/find-a-store",
    "https://www.iwc.com/mo-en/find-a-store",
    "https://www.iwc.com/tw-en/find-a-store",
    "https://www.iwc.com/jp-ja/find-a-store",
    "https://www.iwc.com/kr-ko/find-a-store",
    "https://www.iwc.com/sg-en/find-a-store",
    "https://www.iwc.com/my-en/find-a-store",
    "https://www.iwc.com/au-en/find-a-store",
    "https://www.iwc.com/id-en/find-a-store",
    "https://www.iwc.com/ph-en/find-a-store",
    "https://www.iwc.com/no-en/find-a-store",
    "https://www.iwc.com/cy-en/find-a-store",
    "https://www.iwc.com/ee-en/find-a-store",
    "https://www.iwc.com/si-en/find-a-store",
    "https://www.iwc.com/ru-ru/find-a-store",
    "https://www.iwc.cn/cn-zh/find-a-store",
]


class IwcSpider(scrapy.Spider):
    name = "iwc"
    item_attributes = {"brand": "IWC", "brand_wikidata": "Q662902"}
    allowed_domains = ["www.iwc.com", "www.iwc.cn"]
    start_urls = MARKETS
    requires_proxy = True

    def parse(self, response: Response) -> Iterable[Feature]:
        locations = json.JSONDecoder().raw_decode(html.unescape(response.text).split(':locations="', 1)[1])[0]
        for location in locations:
            if location["type"] != "boutique":
                continue
            item = DictParser.parse(location)
            item["street_address"] = merge_address_lines([location["address1"], location["address2"]])
            item["branch"] = (
                item.pop("name")
                .removeprefix("IWC Schaffhausen Flagship Boutique - ")
                .removeprefix("IWC Schaffhausen Boutique - ")
                .removeprefix("IWC Schaffhausen Boutique – ")
                .removeprefix("IWC Schaffhausen Boutique  -  ")
                .removeprefix("IWC Schaffhausen Boutique  ")
                .strip()
            )
            oh = OpeningHours()
            for day, spec in location["openingHours"].items():
                if spec["isClosed"]:
                    oh.set_closed(day)
                for interval in spec["openIntervals"]:
                    oh.add_range(day, interval["start"], interval["end"])
            item["opening_hours"] = oh
            apply_category(Categories.SHOP_WATCHES, item)
            yield item
