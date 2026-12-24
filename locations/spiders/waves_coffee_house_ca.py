from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class WavesCoffeeHouseCASpider(SitemapSpider, StructuredDataSpider):
    name = "waves_coffee_house_ca"
    item_attributes = {"brand": "Waves Coffee House", "brand_wikidata": "Q114096538"}
    sitemap_urls = ["https://wavescoffee.ca/robots.txt"]
    sitemap_rules = [(r"/location/[^/]+/$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    name_is_branch = True
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["addr_full"] = ld_data["address"]["address"]
        item["twitter"] = None
        apply_category(Categories.CAFE, item)
        yield item
