import re
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ArgosVeterinaireFRSpider(SitemapSpider, StructuredDataSpider):
    name = "argos_veterinaire_fr"
    item_attributes = {"brand": "Argos Vétérinaire", "brand_wikidata": "Q140172621"}
    sitemap_urls = ["https://www.argos-veterinaire.com/sitemap.xml"]
    sitemap_rules = [(r"/nos-cliniques-veterinaires-2/clinique/([^/]+)", "parse")]
    wanted_types = ["VeterinaryCare"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = re.sub(r"^(Clinique|Cabinet) vétérinaire Argos ", "", item["branch"])
        apply_category(Categories.VETERINARY, item)
        yield item
