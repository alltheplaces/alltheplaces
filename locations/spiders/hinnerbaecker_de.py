from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS_DE, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class HinnerbaeckerDESpider(SitemapSpider, StructuredDataSpider):
    name = "hinnerbaecker_de"
    item_attributes = {
        "brand_wikidata": "Q107985183",
        "brand": "Hinnerbäcker",
    }
    sitemap_urls = ["https://hinnerbaecker.com/sitemap.xml"]
    sitemap_rules = [(r"/filialen/fil-\d+/$", "parse_sd")]
    wanted_types = ["Bakery"]
    drop_attributes = {"email", "facebook"}

    def pre_process_data(self, ld_data: dict, **kwargs):
        for rule in ld_data["openingHoursSpecification"]:
            rule["dayOfWeek"] = sanitise_day(rule["dayOfWeek"], DAYS_DE)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.split("/")[-2]
        item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("Hinnerbäcker ")
        yield item
