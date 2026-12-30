import json
from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.linked_data_parser import LinkedDataParser
from locations.spiders.hsbc import HsbcSpider


class HsbcUSSpider(CrawlSpider):
    name = "hsbc_us"
    item_attributes = HsbcSpider.item_attributes
    start_urls = ["https://www.us.hsbc.com/wealth-center/list/"]
    rules = [Rule(LinkExtractor(allow=r"/wealth-center/list/\w"), callback="parse")]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        raw_data = json.loads(response.xpath('//*[@type= "application/ld+json"]/text()').get())
        item = LinkedDataParser.parse_ld(raw_data, time_format="%I%p")
        item["phone"] = raw_data["contactPoint"][0]["telephone"]
        item["ref"] = item["website"] = response.url
        apply_category(Categories.BANK, item)
        yield item
