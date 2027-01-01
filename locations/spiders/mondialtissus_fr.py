from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MondialtissusFRSpider(SitemapSpider, StructuredDataSpider):
    name = "mondialtissus_fr"
    item_attributes = {
        "brand": "Mondial Tissus",
        "brand_wikidata": "Q17635288",
    }
    sitemap_urls = ["https://magasins.mondialtissus.fr/robots.txt"]
    sitemap_rules = [
        (r"^https://magasins\.mondialtissus\.fr/[\w-]+/[\w-]+/[\w-]+$", "parse"),
    ]
    custom_settings = {"DOWNLOAD_TIMEOUT": 120}
    drop_attributes = {"facebook", "image", "phone"}  # image is a generic brand banner, not per-store

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name", "").removeprefix("Mondial Tissus ")
        apply_category(Categories.SHOP_FABRIC, item)
        yield item
