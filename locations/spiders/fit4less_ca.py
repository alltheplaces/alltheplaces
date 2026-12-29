from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class Fit4lessCASpider(SitemapSpider, StructuredDataSpider):
    name = "fit4less_ca"
    item_attributes = {"brand": "Fit4Less", "brand_wikidata": "Q64821050"}
    sitemap_urls = ["https://www.fit4less.ca/robots.txt"]
    sitemap_rules = [
        (r"/locations/provinces/[^/]+/[^/]+/[^/]+$", "parse"),
        (r"/british-columbia/[^/]+/[^/]+$", "parse"),
    ]
    wanted_types = ["ExerciseGym"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Fit4Less").strip("- ")
        item["image"] = None
        apply_category(Categories.GYM, item)
        yield item
