import json
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.google_url import url_to_coords
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LesSchwabUSSpider(SitemapSpider, StructuredDataSpider):
    name = "les_schwab_us"
    item_attributes = {"brand": "Les Schwab Tire Center", "brand_wikidata": "Q6529977"}
    sitemap_urls = ["https://www.lesschwab.com/sitemap-custom-stores.xml"]
    sitemap_rules = [(r"^https://www\.lesschwab\.com/stores/[a-z]{2}/[^/]+/[^/]+/?$", "parse")]
    wanted_types = ["TireShop"]
    search_for_twitter = False
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["lat"], item["lon"] = url_to_coords(
            json.loads(response.xpath("//*[@pagedictionary]/@pagedictionary").get())["staticMapUrl"]
        )
        apply_category(Categories.SHOP_TYRES, item)

        yield item
