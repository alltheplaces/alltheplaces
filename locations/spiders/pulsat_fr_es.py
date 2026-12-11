from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class PulsatFRESSpider(SitemapSpider, StructuredDataSpider):
    name = "pulsat_fr_es"
    item_attributes = {"brand": "Pulsat", "brand_wikidata": "Q121323223"}
    drop_attributes = {"facebook"}  # same national Facebook page on every store
    name_is_branch = True
    sitemap_urls = ["https://magasins.pulsat.fr/sitemap.xml"]
    sitemap_rules = [(r"/\d+-pulsat-", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rsplit("/", 1)[-1].split("-", 1)[0]
        item["branch"] = item["branch"].removeprefix("PULSAT").strip()
        apply_category(Categories.SHOP_ELECTRONICS, item)
        yield item
