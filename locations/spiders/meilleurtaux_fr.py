from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MeilleurtauxFRSpider(SitemapSpider, StructuredDataSpider):
    name = "meilleurtaux_fr"
    item_attributes = {"brand": "Meilleurtaux", "brand_wikidata": "Q3304699"}
    sitemap_urls = ["https://agence.meilleurtaux.com/sitemap.xml"]
    sitemap_rules = [(r"/meilleurtaux[^/]*$", "parse_sd")]
    wanted_types = [["LocalBusiness", "FinancialService"]]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        name = item.pop("name")
        if not name.lower().startswith("meilleurtaux"):
            return
        item["branch"] = name[len("meilleurtaux") :].lstrip().removesuffix(" courtier en crédit immobilier")
        apply_category(Categories.OFFICE_FINANCIAL, item)
        yield item
