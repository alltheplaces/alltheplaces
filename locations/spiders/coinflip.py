from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class CoinflipSpider(SitemapSpider, StructuredDataSpider):
    name = "coinflip"
    item_attributes = {"brand": "CoinFlip", "brand_wikidata": "Q109850256"}
    sitemap_urls = ["https://coinflip.tech/locations-sitemap.xml"]
    sitemap_rules = [(r"https://locations.coinflip.tech/[^/]+/[^/]+/[^/]+/[^/]+$", "parse_sd")]
    wanted_types = ["AutomatedTeller"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "CONCURRENT_REQUESTS": 1, "USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.ATM, item)
        yield item
