from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class NorthItaliaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "north_italia_us"
    item_attributes = {"brand": "North Italia", "brand_wikidata": "Q140197733"}
    sitemap_urls = ["https://www.northitalia.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("North Italia").strip(" -")
        apply_category(Categories.RESTAURANT, item)
        yield item
