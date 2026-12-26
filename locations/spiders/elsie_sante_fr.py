from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ElsieSanteFRSpider(SitemapSpider, StructuredDataSpider):
    name = "elsie_sante_fr"
    item_attributes = {"brand": "Elsie Santé", "brand_wikidata": "Q127603214"}
    sitemap_urls = ["https://pharmacie.elsie-sante.fr/robots.txt"]
    sitemap_follow = ["locationsitemap"]
    sitemap_rules = [(r"^https://pharmacie.elsie-sante.fr/(\d+)-.+$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    drop_attributes = {"facebook", "image", "twitter"}  # twitter is a junk intent link on store pages

    def pre_process_data(self, feature: dict) -> None:
        if "facebook.com" in str(feature.get("url")) and feature.get("@id"):
            feature["url"] = feature["@id"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        apply_category(Categories.PHARMACY, item)
        yield item
