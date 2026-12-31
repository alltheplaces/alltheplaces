from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AceAndTateSpider(SitemapSpider, StructuredDataSpider):
    name = "ace_and_tate"
    item_attributes = {"brand": "Ace & Tate", "brand_wikidata": "Q110516413"}
    sitemap_urls = ["https://www.aceandtate.com/robots.txt"]
    sitemap_rules = [(r"/nl-en/stores/[\w-]+/[\w-]+/[\w-]+$", "parse_sd")]
    wanted_types = ["Optician"]
    time_format = "%H:%M:%S"
    drop_attributes = {"name", "image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["website"] = response.url
        # JSON-LD streetAddress omits the house number
        item["street_address"] = response.xpath('//p/a[contains(@href, "maps.google.com")]/text()').get()
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
