from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class SwarovskiSpider(SitemapSpider, StructuredDataSpider, PlaywrightSpider):
    name = "swarovski"
    item_attributes = {"brand": "Swarovski", "brand_wikidata": "Q611115"}
    sitemap_urls = ["https://www.swarovski.com/sitemapindex.xml"]
    sitemap_rules = [(r"https://www.swarovski.com/en-\w+/store/(\d+)/[^/]+$", "parse_sd")]
    sitemap_follow = ["sitemap-cms"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 120 * 1000,
        "CONCURRENT_REQUESTS": 4,
        "USER_AGENT": BROWSER_DEFAULT,
    }

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["addr_full"] = item.pop("street_address")
        item["branch"] = item.pop("name").removeprefix("SWAROVSKI ")
        item["lat"] = response.xpath("//@data-lat").get()
        item["lon"] = response.xpath("//@data-lng").get()
        item["country"] = response.xpath("//@data-country").get()
        item.pop("state", None)  # The state field often contains the country name.
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
