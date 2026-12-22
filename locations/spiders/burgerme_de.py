from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.structured_data_spider import StructuredDataSpider


class BurgermeDESpider(CrawlSpider, StructuredDataSpider):
    name = "burgerme_de"
    item_attributes = {"brand": "burgerme", "brand_wikidata": "Q108866856"}
    start_urls = ["https://www.burgerme.de/standorte/"]
    rules = [
        Rule(
            LinkExtractor(allow=r"/standorte/(?:[^/]+/)?[^/]+/?$", restrict_xpaths='//*[@id="so-list"]//li'),
            callback="parse",
        )
    ]
    wanted_types = ["Restaurant", "FoodEstablishment"]
