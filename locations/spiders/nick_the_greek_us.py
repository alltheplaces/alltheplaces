from typing import Any

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class NickTheGreekUSSpider(CrawlSpider):
    name = "nick_the_greek_us"
    item_attributes = {"brand": "Nick The Greek", "brand_wikidata": "Q117222612"}
    start_urls = ["https://www.nickthegreek.com/find-a-location/"]
    rules = [Rule(LinkExtractor(restrict_xpaths='//a[@class="nf-name"]'), callback="parse_store")]

    def parse_store(self, response: Response, **kwargs: Any) -> Any:
        item = Feature()
        item["ref"] = item["website"] = response.url
        item["branch"] = response.xpath("//iframe/@title").get().removeprefix("Map of Nick the Greek ")
        info = response.xpath('//div[@class="ntg-info"]')
        item["phone"] = info.xpath('.//a[starts-with(@href, "tel:")]/@href').get()
        item["addr_full"] = merge_address_lines(info.xpath('.//a[contains(@href, "/maps/dir/")]/text()').getall())
        item["opening_hours"] = OpeningHours()
        for day in info.xpath('.//ul[@class="ntg-hours"]/li'):
            item["opening_hours"].add_ranges_from_string(" ".join(day.xpath("./span/text()").getall()))
        apply_category(Categories.FAST_FOOD, item)
        yield item
