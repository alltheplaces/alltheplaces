from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RedWingSpider(SitemapSpider, StructuredDataSpider):
    name = "red_wing"
    item_attributes = {"brand": "Red Wing", "brand_wikidata": "Q934096"}
    sitemap_urls = ["https://stores.redwingshoes.com/sitemap.xml"]
    wanted_types = ["ShoeStore"]
    drop_attributes = {"image", "name"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.SHOP_SHOES, item)
        yield item
