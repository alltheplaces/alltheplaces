from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BodyMinuteFRSpider(SitemapSpider, StructuredDataSpider):
    name = "body_minute_fr"
    item_attributes = {
        "brand": "Body Minute",
        "brand_wikidata": "Q104972220",
    }
    sitemap_urls = ["https://bodyminute.com/robots.txt"]
    sitemap_urls = ["https://bodyminute.com/institute-sitemap1.xml"]
    allowed_domains = ["bodyminute.com"]
    sitemap_rules = [
        (r"/instituts/[^/]+/$", "parse_sd"),
    ]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Bodyminute ")
        apply_category(Categories.SHOP_BEAUTY, item)
        yield item
