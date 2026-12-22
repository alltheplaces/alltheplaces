from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class BridgeheadCASpider(CrawlSpider, StructuredDataSpider):
    name = "bridgehead_ca"
    item_attributes = {"brand": "Bridgehead", "brand_wikidata": "Q4966509"}
    start_urls = ["https://www.bridgehead.ca/pages/locations"]
    rules = [Rule(LinkExtractor(allow=r"/pages/coffeehouse-[\w-]+$"), callback="parse_sd")]
    wanted_types = ["CafeOrCoffeeShop"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Bridgehead ")
        apply_category(Categories.COFFEE_SHOP, item)
        yield item
