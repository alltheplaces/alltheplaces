from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AspenDentalUSSpider(SitemapSpider, StructuredDataSpider):
    name = "aspen_dental_us"
    item_attributes = {"brand": "Aspen Dental", "brand_wikidata": "Q4807808"}
    sitemap_urls = ["https://www.aspendental.com/dentist/sitemap.xml"]
    sitemap_rules = [(r"/dentist/[a-z]{2}/[^/]+/[^/]+/$", "parse")]
    wanted_types = ["MedicalBusiness"]
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["image"] = None
        item["branch"] = item.pop("name").removeprefix("Aspen Dental - ")
        apply_category(Categories.DENTIST, item)
        yield item
