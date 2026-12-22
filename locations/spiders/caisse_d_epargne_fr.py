from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CaisseDEpargneFRSpider(SitemapSpider, StructuredDataSpider):
    name = "caisse_d_epargne_fr"
    item_attributes = {"brand": "Caisse d'Épargne", "brand_wikidata": "Q1547738"}
    sitemap_urls = ["https://www.agences.caisse-epargne.fr/sitemap_pois.xml"]
    sitemap_rules = [(r"/fr/(?:agence|centre-affaires)/", "parse")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["image"] = None
        item["branch"] = item.pop("name").removeprefix("Agence ").removeprefix("Centre d'affaires ")
        if "Distributeur automatique de billets" in response.text:
            atm = item.deepcopy()
            atm["ref"] += "-ATM"
            atm["opening_hours"] = None
            apply_category(Categories.ATM, atm)
            yield atm
        apply_category(Categories.BANK, item)
        yield item
