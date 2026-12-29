from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class GetraenkeHoffmannDESpider(SitemapSpider, StructuredDataSpider):
    name = "getraenke_hoffmann_de"
    item_attributes = {"brand": "Getränke Hoffmann", "brand_wikidata": "Q19284021"}
    sitemap_urls = ["https://standorte.getraenke-hoffmann.de/robots.txt"]
    sitemap_rules = [(r"^(?!.*/en/)[^/]+(/[^/]*){5,}", "parse_sd")]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["website"] = response.url
        apply_category(Categories.SHOP_BEVERAGES, item)
        yield item
