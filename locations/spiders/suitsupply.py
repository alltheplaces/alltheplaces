from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SuitsupplySpider(SitemapSpider, StructuredDataSpider):
    name = "suitsupply"
    item_attributes = {"brand": "Suitsupply", "brand_wikidata": "Q17149142"}
    sitemap_urls = ["https://suitsupply.com/sitemap_index.xml"]
    sitemap_rules = [(r"https://suitsupply.com/en-us/stores/[^/]+", "parse_sd")]
    sitemap_follow = ["stores"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        yield item
