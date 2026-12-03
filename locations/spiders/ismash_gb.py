import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class IsmashGBSpider(CrawlSpider, StructuredDataSpider):
    name = "ismash_gb"
    item_attributes = {"brand": "iSmash", "name": "iSmash", "brand_wikidata": "Q42306824"}
    start_urls = ["https://www.ismash.com/pages/locations"]
    rules = [Rule(LinkExtractor(allow=r"/pages/ismash-"), callback="parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("iSmash - ")
        if lat_lon := re.search(r"https:\/\/www\.google\.com\/maps\?ll=(\d+\.\d+),(-?\d+\.\d+)", ld_data.get("hasMap")):
            item["lat"], item["lon"] = lat_lon.groups()
        apply_category(Categories.CRAFT_ELECTRONICS_REPAIR, item)
        yield item
