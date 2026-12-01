from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SalvatoreFerragamoSpider(SitemapSpider, StructuredDataSpider):
    name = "salvatore_ferragamo"
    item_attributes = {"brand": "Salvatore Ferragamo", "brand_wikidata": "Q3946053"}
    sitemap_urls = ["https://store.ferragamo.com/sitemap/sitemap_en.xml"]
    sitemap_rules = [(r"/en/", "parse_sd")]
    wanted_types = ["ClothingStore"]
    name_is_branch = True
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item["branch"].removeprefix("Ferragamo - ")

        apply_category(Categories.SHOP_SHOES, item)

        yield item
