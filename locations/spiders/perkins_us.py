from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class PerkinsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "perkins_us"
    item_attributes = {"brand": "Perkins", "brand_wikidata": "Q7169056"}
    allowed_domains = ["www.perkinsrestaurants.com", "perkinsrestaurants.com"]
    sitemap_urls = ["https://perkinsrestaurants.com/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+/[^/]+/[^/]+$", "parse_sd")]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = ld_data.get("identifier") or item["ref"]
        yield item
