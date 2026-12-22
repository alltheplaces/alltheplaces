import re
from typing import Any

from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class SportClipsUSSpider(CrawlSpider, StructuredDataSpider):
    name = "sport_clips_us"
    item_attributes = {"brand": "Sport Clips", "brand_wikidata": "Q7579310"}
    allowed_domains = ["sportclips.com"]
    start_urls = ["https://sportclips.com/states"]
    rules = [
        Rule(LinkExtractor(allow=[r"/states/[\w-]+$"]), follow=True),
        Rule(LinkExtractor(allow=[r"/states/[\w-]+/[\w-]+$"]), follow=True),
        Rule(LinkExtractor(allow=[r"/us-[a-z]{2}-[\w-]+-[a-z]{2}\d+"]), callback="parse_sd"),
    ]

    drop_attributes = ["contact:twitter"]

    def post_process_item(self, item: Any, response: Any, ld_data: dict, **kwargs: Any) -> Any:
        item["branch"] = re.sub(r"^Sport Clips Haircuts? (?:of |at )?", "", item.pop("name"))
        apply_category(Categories.SHOP_HAIRDRESSER, item)
        yield item
