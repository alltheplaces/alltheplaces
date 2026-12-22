from typing import Iterable

from scrapy.http import Response, TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import StructuredDataSpider


class NorthwestBankSpider(SitemapSpider, StructuredDataSpider):
    name = "northwest_bank"
    item_attributes = {"brand": "Northwest Bank", "brand_wikidata": "Q7060191"}
    sitemap_urls = ["https://locations.northwest.bank/sitemap.xml"]
    sitemap_rules = [(r"https://locations.northwest.bank/[^/]+/[^/]+/[^/]+", "parse_sd")]

    def iter_linked_data(self, response: Response) -> Iterable[dict]:
        for ld_obj in LinkedDataParser.iter_linked_data(response):
            if ld_obj.get("credentialSubject"):
                yield ld_obj["credentialSubject"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.BANK, item)
        yield item
