from typing import Iterable

from scrapy.http import TextResponse
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class UnePieceEnPlusFRSpider(CrawlSpider, StructuredDataSpider):
    name = "une_piece_en_plus_fr"
    item_attributes = {"brand": "Une pièce en plus", "brand_wikidata": "Q130578849"}
    start_urls = ["https://www.unepieceenplus.com/garde-meuble/"]
    rules = [
        Rule(LinkExtractor(allow=r"/garde-meuble/[^/]+/$")),
        Rule(LinkExtractor(restrict_xpaths='//*[@itemtype="https://schema.org/SelfStorage"]'), callback="parse_sd"),
    ]
    time_format = "%H:%M:%S"

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # Typos in the displayed hours (e.g. "07;00") are published as midnight in the structured data.
        if any("00:00:00" in (rule["opens"], rule["closes"]) for rule in ld_data["openingHoursSpecification"]):
            ld_data.pop("openingHoursSpecification")

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.xpath('//a/@href[contains(., "siteid=")]').re_first(r"siteid=(\w+)")
        item["branch"] = item.pop("name").removeprefix("Une Pièce en Plus - ")
        apply_category(Categories.SHOP_STORAGE_RENTAL, item)
        yield item
