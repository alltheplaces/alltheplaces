from collections.abc import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CafpiFRSpider(SitemapSpider, StructuredDataSpider):
    name = "cafpi_fr"
    item_attributes = {"brand": "Cafpi", "brand_wikidata": "Q2932922"}
    allowed_domains = ["www.cafpi.fr"]
    sitemap_urls = ["https://www.cafpi.fr/waytoparadise.xml"]
    sitemap_rules = [(r"/agences/[^/]+$", "parse_sd")]
    wanted_types = ["FinancialService"]
    drop_attributes = {"twitter"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url
        if name := item.pop("name", None):
            item["branch"] = name.removeprefix("CAFPI - ").removeprefix("CAFPI ").strip()
        if item.get("facebook") and item["facebook"].rstrip("/").lower().endswith("/cafpi"):
            item.pop("facebook", None)
        if item.get("image") and "/others/agency." in item["image"]:
            item.pop("image", None)
        apply_category(Categories.OFFICE_FINANCIAL, item)
        yield item
