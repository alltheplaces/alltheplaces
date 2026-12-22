from typing import Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LoetjeNLSpider(SitemapSpider, StructuredDataSpider):
    name = "loetje_nl"
    item_attributes = {"brand": "Loetje", "brand_wikidata": "Q60729740"}
    sitemap_urls = ["https://www.loetje.nl/robots.txt"]
    sitemap_follow = [r"location-sitemap"]
    sitemap_rules = [(r"/locaties/[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Loetje").strip("- ")
        if place_id := parse_qs(urlparse(ld_data["hasMap"]).query).get("query_place_id"):
            item["extras"]["ref:google:place_id"] = place_id[0]
        apply_category(Categories.RESTAURANT, item)
        yield item
