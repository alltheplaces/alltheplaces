from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import extract_google_position
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BostonTeaPartyGBSpider(SitemapSpider, StructuredDataSpider):
    name = "boston_tea_party_gb"
    item_attributes = {"brand": "Boston Tea Party", "brand_wikidata": "Q23461358"}
    sitemap_urls = ["https://bostonteaparty.co.uk/robots.txt"]
    sitemap_rules = [(r"/cafes/[^/]+/$", "parse_sd")]
    wanted_types = ["CafeOrCoffeeShop"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Boston Tea Party").strip("- ")
        extract_google_position(item, response)
        apply_category(Categories.CAFE, item)
        yield item
