from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class FlyingPiePizzariaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "flying_pie_pizzaria_us"
    item_attributes = {"brand": "Flying Pie Pizzaria"}
    allowed_domains = ["flyingpie.com"]
    sitemap_urls = ["https://flyingpie.com/sitemap.xml"]
    sitemap_rules = [("/locations/", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.RESTAURANT, item)
        yield item
