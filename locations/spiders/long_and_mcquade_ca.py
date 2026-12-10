import re
from typing import Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LongAndMcquadeCASpider(CrawlSpider, StructuredDataSpider):
    name = "long_and_mcquade_ca"
    item_attributes = {"brand": "Long & McQuade", "brand_wikidata": "Q6672180"}
    start_urls = ["https://www.long-mcquade.com/locations/"]
    drop_attributes = {"facebook", "twitter"}
    rules = [Rule(LinkExtractor(allow=r"/location/[^/]+/[^/]+/$"), callback="parse_sd")]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Long & McQuade ")
        hours = " ".join(response.xpath('//h3[contains(., "Store Hours")]/following-sibling::p//text()').getall())
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(hours)
        # Some Quebec stores list hours in French, e.g. "Lundi : 9:30 h - 17:30 h"
        item["opening_hours"].add_ranges_from_string(
            re.sub(r"(\d)\s*h\b", r"\1", hours), days=DAYS_FR, closed=CLOSED_FR, delimiters=DELIMITERS_FR
        )
        yield item
