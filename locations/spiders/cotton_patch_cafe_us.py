from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CottonPatchCafeUSSpider(SitemapSpider, StructuredDataSpider):
    name = "cotton_patch_cafe_us"
    item_attributes = {"brand": "Cotton Patch Cafe", "brand_wikidata": "Q5175713"}
    sitemap_urls = ["https://cottonpatch.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+/[^/]+/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Cotton Patch Cafe").strip(" -—")

        apply_category(Categories.RESTAURANT, item)
        yield item
