from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CostaVidaUSSpider(CrawlSpider, StructuredDataSpider):
    name = "costa_vida_us"
    item_attributes = {"brand": "Costa Vida", "brand_wikidata": "Q108403192"}
    start_urls = ["https://www.costavida.com/locations/"]
    rules = [
        Rule(
            LinkExtractor(allow=r"/locations/us/[a-z]{2}/[^/]+/[^/]+/$"),
            callback="parse_sd",
        ),
        Rule(LinkExtractor(allow=r"/locations/us/"), follow=True),
    ]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Costa Vida").strip("- ")
        item["extras"]["cuisine"] = "mexican"

        apply_category(Categories.FAST_FOOD, item)

        yield item
