from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RalphsItalianIcesUSSpider(SitemapSpider, StructuredDataSpider):
    name = "ralphs_italian_ices_us"
    item_attributes = {"brand": "Ralph's Italian Ices", "brand_wikidata": "Q62576909"}
    sitemap_urls = ["https://ralphsices.com/robots.txt"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]
    wanted_types = ["IceCreamShop"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Ralph's Famous Italian Ices - ").split(" (")[0]
        apply_category(Categories.ICE_CREAM, item)
        yield item
