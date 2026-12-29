from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ChoicesFlooringAUSpider(SitemapSpider, StructuredDataSpider):
    name = "choices_flooring_au"
    item_attributes = {"brand": "Choices Flooring", "brand_wikidata": "Q117155570"}
    sitemap_urls = ["https://www.choicesflooring.com.au/sitemap-xml"]
    sitemap_rules = [("/stores", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.SHOP_FLOORING, item)
        yield item
