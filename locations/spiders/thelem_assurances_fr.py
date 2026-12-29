from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ThelemAssurancesFRSpider(SitemapSpider, StructuredDataSpider):
    name = "thelem_assurances_fr"
    item_attributes = {"brand": "Thélem Assurances", "brand_wikidata": "Q18745508", "name": "Thélem Assurances"}
    sitemap_urls = ["https://www.thelem-assurances.fr/sitemap.xml"]
    sitemap_rules = [(r"^https://www\.thelem-assurances\.fr/agences/[^/]+/?$", "parse_sd")]
    wanted_types = ["InsuranceAgency"]
    drop_attributes = {"image", "twitter"}

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        for rule in ld_data.get("openingHoursSpecification", []):
            if day := sanitise_day(rule.get("dayOfWeek", ""), DAYS_FR):
                rule["dayOfWeek"] = day

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["website"] = response.url
        item["branch"] = item.pop("name").strip().removeprefix("THÉLEM ASSURANCES ")

        if item.get("facebook") == "https://www.facebook.com/thelem.assurances/":
            item["facebook"] = None

        apply_category(Categories.OFFICE_INSURANCE, item)
        yield item
