from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TealiveMYSpider(SitemapSpider, StructuredDataSpider):
    name = "tealive_my"
    item_attributes = {"brand": "Tealive", "brand_wikidata": "Q95722097"}
    sitemap_urls = ["https://www.tealive.com.my/robots.txt"]
    sitemap_rules = [(r"/outlets/[^/]+/[^/]+/$", "parse")]
    wanted_types = ["CafeOrCoffeeShop"]
    drop_attributes = {"email", "facebook", "image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Tealive ")
        apply_category(Categories.CAFE, item)
        yield item
