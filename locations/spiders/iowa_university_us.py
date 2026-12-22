from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class IowaUniversityUSSpider(SitemapSpider, StructuredDataSpider):
    name = "iowa_university_us"
    item_attributes = {
        "brand": "University of Iowa Hospitals and Clinics",
        "brand_wikidata": "Q7895561",
    }
    sitemap_urls = ["https://uihc.org/sitemap.xml"]
    sitemap_rules = [(r"^https://uihc\.org/(?:childrens/)?locations/[^/]+$", "parse_sd")]
    wanted_types = ["Hospital", "MedicalClinic"]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name")
        item["ref"] = response.url
        if ld_data["@type"] == "Hospital":
            apply_category(Categories.HOSPITAL, item)
        else:
            apply_category(Categories.CLINIC, item)
        yield item
