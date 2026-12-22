from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class PonyCleaningJPSpider(SitemapSpider, StructuredDataSpider):
    name = "pony_cleaning_jp"
    item_attributes = {"brand": "ポニー", "brand_wikidata": "Q88012241"}
    sitemap_urls = ["https://pony-cl.co.jp/robots.txt"]
    sitemap_rules = [(r"/shop/shop_detail/(\d+)$", "parse_sd")]
    wanted_types = ["DryCleaningOrLaundry"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("ポニークリーニング ")
        yield item
