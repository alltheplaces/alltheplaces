from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class DeHypotheekshopNLSpider(SitemapSpider, StructuredDataSpider):
    name = "de_hypotheekshop_nl"
    item_attributes = {"brand": "De Hypotheekshop", "brand_wikidata": "Q124052986"}
    sitemap_urls = ["https://www.hypotheekshop.nl/establishments-sitemap.xml"]
    sitemap_rules = [(r"/vestigingen/[^/]+/$", "parse_sd")]
    wanted_types = ["FinancialService"]
    drop_attributes = {"facebook", "twitter"}

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # Some pages give times with seconds ("09:00:00"), others without
        for rule in ld_data.get("openingHoursSpecification", []):
            rule["opens"] = rule.get("opens", "")[:5]
            rule["closes"] = rule.get("closes", "")[:5]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name", None)
        apply_category(Categories.OFFICE_MORTGAGE, item)

        yield item
