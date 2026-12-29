from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class FirstHorizonBankUSSpider(SitemapSpider, StructuredDataSpider):
    name = "first_horizon_bank_us"
    item_attributes = {"brand": "First Horizon Bank", "brand_wikidata": "Q5453875"}
    sitemap_urls = ["https://www.firsthorizon.com/sitemap-locations.xml"]
    sitemap_rules = [(r"/locations/[A-Z]{2}/[^/]+/[^/]+/\d+$", "parse_sd")]
    wanted_types = ["BankOrCreditUnion"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rsplit("/", 1)[-1]
        item["website"] = response.url
        item["branch"] = item.pop("name")
        apply_category(Categories.BANK, item)
        yield item
