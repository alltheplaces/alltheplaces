from collections.abc import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class RustaSpider(SitemapSpider, StructuredDataSpider):
    name = "rusta"
    item_attributes = {"brand": "Rusta", "brand_wikidata": "Q10658096"}
    sitemap_urls = [
        "https://www.rusta.com/sitemap.xml?batch=0&language=sv-se",
        "https://www.rusta.com/sitemap.xml?batch=0&language=nb-no",
        "https://www.rusta.com/sitemap.xml?batch=0&language=fi-fi",
    ]
    sitemap_rules = [(r"/(?:varuhus|varehus|tavaratalot)/[^/]+$", "parse_sd")]
    wanted_types = ["Store"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["phone"] = item["email"] = None
        apply_category(Categories.SHOP_VARIETY_STORE, item)
        yield item
