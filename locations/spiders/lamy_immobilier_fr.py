from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LamyImmobilierFRSpider(SitemapSpider, StructuredDataSpider):
    name = "lamy_immobilier_fr"
    item_attributes = {"brand": "Lamy", "brand_wikidata": "Q141860989"}
    sitemap_urls = ["https://www.lamy-immobilier.fr/sitemap.xml"]
    sitemap_rules = [(r"/nos-agences-immobilieres/[^/]+/[^/]+/[^/]+/?$", "parse_sd")]
    wanted_types = ["RealEstateAgent"]
    drop_attributes = {"image", "facebook"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = ld_data["identifier"]
        item["branch"] = item.pop("name").removeprefix("Lamy ")
        apply_category(Categories.OFFICE_ESTATE_AGENT, item)
        yield item
