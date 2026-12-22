from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class InextensoFRBELUSpider(SitemapSpider, StructuredDataSpider):
    name = "inextenso_fr_be_lu"
    item_attributes = {"brand": "In Extenso", "brand_wikidata": "Q126758927", "name": "In Extenso"}
    sitemap_urls = ["https://www.inextenso.fr/agence-sitemap.xml"]
    sitemap_rules = [(r"/agence/.+/$", "parse_sd")]
    wanted_types = ["AccountingService"]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("In Extenso ")
        item["country"] = ld_data["address"]["addressCountry"]
        if identifier := ld_data.get("identifier"):
            item["extras"]["ref:FR:SIRET"] = identifier["value"]
        if alternate_name := ld_data.get("alternateName"):
            item["extras"]["alt_name"] = alternate_name
        apply_category(Categories.OFFICE_ACCOUNTANT, item)
        yield item
