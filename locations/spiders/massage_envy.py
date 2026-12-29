from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.items import Feature, set_temporarily_closed
from locations.structured_data_spider import StructuredDataSpider


class MassageEnvySpider(SitemapSpider, StructuredDataSpider):
    name = "massage_envy"
    item_attributes = {"brand": "Massage Envy", "brand_wikidata": "Q10327170"}
    allowed_domains = ["locations.massageenvy.com"]
    search_for_twitter = False
    sitemap_urls = ("https://locations.massageenvy.com/sitemap.xml",)
    sitemap_rules = [
        (r"^https://locations.massageenvy.com/[^/]+/[^/]+/[^/]+.html$", "parse_sd"),
    ]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Massage Envy - ")
        if item["branch"].endswith(" - TEMPORARILY CLOSED"):
            item["branch"] = item["branch"].removesuffix(" - TEMPORARILY CLOSED")
            set_temporarily_closed(item)
        yield item
