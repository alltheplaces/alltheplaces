from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KippieNLSpider(CrawlSpider, StructuredDataSpider):
    name = "kippie_nl"
    item_attributes = {"brand": "Kippie", "brand_wikidata": "Q65970311"}
    start_urls = ["https://www.kippie.nl/winkels"]
    rules = [
        Rule(
            LinkExtractor(allow=r"/winkels/[a-z0-9-]+$", deny=r"/winkels/hoofdkantoor$"),
            callback="parse_sd",
        )
    ]
    search_for_facebook = False
    search_for_twitter = False

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Kippie").strip("- ")
        apply_category(Categories.FAST_FOOD, item)
        yield item
