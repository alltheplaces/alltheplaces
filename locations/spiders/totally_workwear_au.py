from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.structured_data_spider import StructuredDataSpider


class TotallyWorkwearAUSpider(CrawlSpider, StructuredDataSpider):
    name = "totally_workwear_au"
    item_attributes = {"brand": "Totally Workwear", "brand_wikidata": "Q119247989"}
    allowed_domains = ["www.totallyworkwear.com.au"]
    start_urls = ["https://www.totallyworkwear.com.au/pages/stores"]
    rules = [Rule(LinkExtractor(allow=r"/pages/stores/[^/]+$"), callback="parse_sd")]
    wanted_types = ["ClothingStore"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Totally Workwear ")
        yield item
