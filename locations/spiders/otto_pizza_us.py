from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class OttoPizzaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "otto_pizza_us"
    item_attributes = {"brand": "Otto Pizza", "brand_wikidata": "Q124066804"}
    allowed_domains = ["locations.ottoportland.com"]
    sitemap_urls = ["https://locations.ottoportland.com/sitemap.xml"]
    sitemap_rules = [(r"https://locations\.ottoportland\.com/otto-", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image", "name"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.RESTAURANT, item)
        yield item
