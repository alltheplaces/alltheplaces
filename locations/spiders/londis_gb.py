from typing import Iterable

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.open_graph_spider import OpenGraphSpider


class LondisGBSpider(scrapy.spiders.SitemapSpider, OpenGraphSpider):
    name = "londis_gb"
    item_attributes = {"brand": "Londis", "brand_wikidata": "Q21008564"}
    allowed_domains = ["londis.co.uk"]
    sitemap_urls = ["https://www.londis.co.uk/sitemap.xml"]
    sitemap_rules = [("/our-stores/", "parse")]

    def post_process_item(self, item: Feature, response: Response, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
