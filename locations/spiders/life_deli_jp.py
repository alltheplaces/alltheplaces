from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class LifeDeliJPSpider(CrawlSpider, StructuredDataSpider):
    name = "life_deli_jp"
    item_attributes = {"brand": "ライフデリ"}
    allowed_domains = ["lifedeli.jp"]
    start_urls = ["https://lifedeli.jp/shop.php"]
    rules = [Rule(LinkExtractor(restrict_xpaths='//a[contains(@class, "c-box02__ttl")]'), callback="parse_sd")]
    wanted_types = ["FoodEstablishment"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("ライフデリ").removesuffix("店")
        apply_category(Categories.CRAFT_CATERER, item)
        apply_yes_no(Extras.DELIVERY, item, True)
        yield item
