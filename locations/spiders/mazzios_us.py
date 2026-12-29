import re
from json import loads
from typing import Any, Iterable

from scrapy import Selector, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature


class MazziosUSSpider(Spider):
    name = "mazzios_us"
    item_attributes = {"brand": "Mazzio's", "brand_wikidata": "Q3853292"}
    start_urls = ["https://www.mazzios.com/find-a-mazzios/"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        script = response.xpath('//script[contains(text(), "gmwMapObjects")]/text()').get("")
        data = loads(re.search(r"var gmwMapObjects = (\{.*\});", script, re.DOTALL).group(1))
        for locations in data.values():
            for location in locations["locations"]:
                info = Selector(text=location["info_window_content"])
                item = Feature()
                item["ref"] = location["ID"]
                item["lat"] = location["lat"]
                item["lon"] = location["lng"]
                item["website"] = info.xpath('//div[contains(@class, "title")]//a/@href').get()
                parts = [
                    part.strip() for part in info.xpath('//div[contains(@class, "title")]//a/text()').get().split(",")
                ]
                item["street_address"] = ", ".join(parts[:-2])
                item["city"] = parts[-2]
                item["state"] = parts[-1]
                apply_category(Categories.RESTAURANT, item)
                yield item
