from collections.abc import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AtuDESpider(SitemapSpider, StructuredDataSpider):
    name = "atu_de"
    item_attributes = {"brand": "A.T.U", "brand_wikidata": "Q784721"}
    allowed_domains = ["autowerkstatt.atu.de"]
    sitemap_urls = ["https://autowerkstatt.atu.de/sitemap-centres.xml"]
    sitemap_rules = [(r"atu\.de/[^/]+/[^/]+/[^/]+$", "parse_sd")]
    wanted_types = ["AutoRepair"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("ATU ")
        apply_category(Categories.SHOP_CAR_REPAIR, item)
        yield item
