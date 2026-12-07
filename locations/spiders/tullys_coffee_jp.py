from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import DAYS_JP, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TullysCoffeeJPSpider(CrawlSpider, StructuredDataSpider):
    name = "tullys_coffee_jp"
    item_attributes = {"brand": "タリーズコーヒー", "brand_wikidata": "Q3541983"}
    start_urls = ["https://shop.tullys.co.jp/all"]
    rules = [Rule(LinkExtractor(allow=r"/detail/\d+$"), callback="parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("タリーズコーヒー").strip()

        oh = OpeningHours()
        for line in response.xpath('//div[@class="business-hour__detail"]/span/text()').getall():
            day, hours = line.split()
            if "～" in hours:
                oh.add_range(DAYS_JP[day], *hours.split("～"))
        item["opening_hours"] = oh

        apply_category(Categories.COFFEE_SHOP, item)
        yield item
