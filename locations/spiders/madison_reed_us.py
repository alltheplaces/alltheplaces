from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MadisonReedUSSpider(SitemapSpider, StructuredDataSpider):
    name = "madison_reed_us"
    item_attributes = {
        "brand": "Madison Reed",
        "brand_wikidata": "Q60770929",
    }
    sitemap_urls = ["https://www.madison-reed.com/sitemap.xml"]
    sitemap_rules = [(r"/colorbar/locations/[^/]+$", "parse_sd")]
    wanted_types = ["HairSalon"]
    drop_attributes = {"image", "facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removesuffix(" Hair Color Bar")
        apply_category(Categories.SHOP_BEAUTY, item)
        yield item
