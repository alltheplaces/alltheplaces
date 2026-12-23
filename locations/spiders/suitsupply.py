from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS


class SuitsupplySpider(SitemapSpider, StructuredDataSpider, PlaywrightSpider):
    name = "suitsupply"
    item_attributes = {"brand": "Suitsupply", "brand_wikidata": "Q17149142"}
    sitemap_urls = ["https://suitsupply.com/sitemap_index.xml"]
    sitemap_rules = [(r"https://suitsupply.com/en-us/stores/[^/]+", "parse_sd")]
    sitemap_follow = ["stores"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        yield item
