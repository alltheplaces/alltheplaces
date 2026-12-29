import re
from typing import Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class VelvetTacoSpider(StructuredDataSpider):
    name = "velvet_taco"
    item_attributes = {"brand": "Velvet Taco", "brand_wikidata": "Q136400358"}
    start_urls = ["https://www.velvettaco.com/locations/"]
    wanted_types = ["Restaurant"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Request]:
        for url in re.findall(r"perma:\s*'(https://www\.velvettaco\.com/location/[^']+)'", response.text):
            if "coming-soon" not in url:
                yield Request(url, callback=self.parse_sd)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Velvet Taco - ").removeprefix("Velvet Taco – ")
        item["image"] = None
        apply_category(Categories.FAST_FOOD, item)
        yield item
