from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class HappyItalyNLSpider(SitemapSpider, StructuredDataSpider):
    name = "happy_italy_nl"
    item_attributes = {"brand": "Happy Italy", "brand_wikidata": "Q107669916"}
    sitemap_urls = ["https://happyitaly.nl/robots.txt"]
    sitemap_rules = [(r"/locaties/[^/]+/$", "parse")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Happy Italy ")
        apply_category(Categories.RESTAURANT, item)
        yield item
