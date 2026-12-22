from typing import Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KibekDESpider(CrawlSpider, StructuredDataSpider):
    name = "kibek_de"
    item_attributes = {"brand": "Kibek", "brand_wikidata": "Q2404181"}
    start_urls = ["https://www.kibek.de/kibek-haeuser"]
    rules = [Rule(LinkExtractor(allow=r"/StoreLocator/detail/"), callback="parse_sd")]
    wanted_types = ["HomeGoodsStore"]
    drop_attributes = {"facebook", "image", "twitter"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        # Each page also has a site-wide store object with rounded coordinates.
        if not ld_data["@id"].endswith("#localbusiness"):
            return
        item["ref"] = response.url
        item["branch"] = item.pop("name").removeprefix("Kibek-Haus ")
        yield item
