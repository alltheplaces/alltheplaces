from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AxisBankINSpider(SitemapSpider, StructuredDataSpider):
    name = "axis_bank_in"
    item_attributes = {"brand": "Axis Bank", "brand_wikidata": "Q2003549"}
    custom_settings = {"CONCURRENT_REQUESTS": 1, "DOWNLOAD_TIMEOUT": 300}
    sitemap_urls = ["https://branch.axis.bank.in/sitemap.xml"]
    sitemap_rules = [(r"http://branch.axis.bank.in/[^/]+/Home$", "parse_sd")]
    drop_attributes = {"phone"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["name"] = item["name"].removeprefix("Axis Bank ")
        item["addr_full"] = item.pop("street_address")
        if "ATM" in item["name"]:
            apply_category(Categories.ATM, item)
        else:
            apply_category(Categories.BANK, item)
        yield item
