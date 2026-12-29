from typing import Any

from scrapy import Selector
from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT


class UciCinemasITSpider(CrawlSpider):
    name = "uci_cinemas_it"
    item_attributes = {"brand": "UCI", "brand_wikidata": "Q521922"}
    start_urls = ["https://ucicinemas.it/cinema/"]
    rules = [Rule(LinkExtractor(allow=r"/cinema/uci-.*"), callback="parse")]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    requires_proxy = True

    def parse(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        item["name"] = response.xpath("//h1/text()").get()
        cinema = LinkedDataParser.find_linked_data(response, "MovieTheater")
        # streetAddress is the whole address as HTML; addressLocality is often the province, not the town.
        item["addr_full"] = merge_address_lines(
            Selector(text=cinema["address"]["streetAddress"]).xpath("//text()").getall()
        )
        item["lat"] = cinema["geo"]["latitude"]
        item["lon"] = cinema["geo"]["longitude"]
        item["ref"] = item["website"] = response.url
        yield item
