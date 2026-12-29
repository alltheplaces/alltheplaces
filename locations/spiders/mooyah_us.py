from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MooyahUSSpider(SitemapSpider, StructuredDataSpider):
    name = "mooyah_us"
    item_attributes = {"brand": "Mooyah", "brand_wikidata": "Q6908759"}
    sitemap_urls = ["https://www.mooyah.com/locations/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+-\d+/?$", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"twitter"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").split(" (Now Open")[0]
        apply_category(Categories.FAST_FOOD, item)
        yield item
