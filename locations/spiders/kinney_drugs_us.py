from typing import Any, Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class KinneyDrugsUSSpider(CrawlSpider, StructuredDataSpider):
    name = "kinney_drugs_us"
    item_attributes = {"brand": "Kinney Drugs", "brand_wikidata": "Q6414090"}
    allowed_domains = ["kinneydrugs.com"]
    start_urls = ["https://kinneydrugs.com/locations/"]
    rules = [Rule(LinkExtractor(allow=r"/locations/pharmacy/\d+/$"), callback="parse_sd")]
    wanted_types = ["Store"]
    time_format = "%I:%M %p"
    drop_attributes = {"name", "image"}

    def post_process_item(
        self, item: Feature, response: TextResponse, ld_data: dict, **kwargs: Any
    ) -> Iterable[Feature]:
        item["ref"] = ld_data["branchCode"]
        apply_category(Categories.PHARMACY, item)
        yield item
