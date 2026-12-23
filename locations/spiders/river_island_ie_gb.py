from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider


class RiverIslandIEGBSpider(CrawlSpider, StructuredDataSpider, PlaywrightSpider):
    name = "river_island_ie_gb"
    item_attributes = {"brand": "River Island", "brand_wikidata": "Q2670328"}
    allowed_domains = ["riverisland.com"]
    start_urls = ["https://www.riverisland.com/river-island-stores"]
    rules = [Rule(LinkExtractor(allow="how-can-we-help/find-a-store/"), callback="parse_sd")]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["lat"] = float(ld_data["latitude"])
        item["lon"] = float(ld_data["longitude"])
        item["branch"] = item.pop("name").removeprefix("River Island ")
        if item["state"] == "Republic of Ireland":
            item["state"] = None
            item["country"] = "IE"
        else:
            item["country"] = "GB"
        if item["city"] == "United Kingdom":
            item["city"] = None
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
