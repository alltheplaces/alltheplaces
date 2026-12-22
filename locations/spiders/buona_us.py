from typing import Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BuonaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "buona_us"
    item_attributes = {"brand": "Buona", "brand_wikidata": "Q23461372"}
    sitemap_urls = ["https://buona.com/sitemap_index.xml"]
    sitemap_follow = [r"page-sitemap\.xml"]
    sitemap_rules = [(r"/locations/(?![^/]*template)[^/]+/$", "parse_sd")]
    wanted_types = ["FastFoodRestaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Buona").removeprefix(" Restaurant").strip("- ")
        if place_id := parse_qs(urlparse(ld_data["hasMap"]).query).get("query_place_id"):
            item["extras"]["ref:google:place_id"] = place_id[0]
        apply_category(Categories.FAST_FOOD, item)
        yield item
