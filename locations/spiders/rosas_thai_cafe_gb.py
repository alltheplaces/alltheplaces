from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RosasThaiCafeGBSpider(SitemapSpider, StructuredDataSpider):
    name = "rosas_thai_cafe_gb"
    item_attributes = {"brand": "Rosa's Thai Cafe", "brand_wikidata": "Q110413602"}
    sitemap_urls = ["https://rosasthai.com/robots.txt"]
    sitemap_follow = ["/locations-sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if item.get("facebook") == "https://www.facebook.com/RosasThaiUK/":
            item["facebook"] = None

        item["branch"] = item.pop("name").removeprefix("Rosa's Thai ").removesuffix(" Restaurant")

        apply_category(Categories.RESTAURANT, item)
        yield item
