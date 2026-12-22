import re
from typing import Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class BurlexBGSpider(SitemapSpider):
    name = "burlex_bg"
    item_attributes = {"brand": "Бурлекс", "brand_wikidata": "Q124736705"}
    sitemap_urls = ["https://burlex.bg/shops-sitemap.xml"]
    # The English pages only cover some of the shops.
    sitemap_rules = [(r"\.bg/shops/", "parse")]

    def parse(self, response: Response) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.xpath('//link[@rel="shortlink"]/@href').get().split("?p=")[1]
        item["website"] = response.url
        item["branch"] = response.xpath('//div[@class="col-right"]/h2/text()').get().removeprefix("Бурлекс ")
        item["addr_full"] = response.xpath('//div[@class="shop-address"]/p/text()').get()
        if coords := re.search(r"!3d(-?[\d.]+)!4d(-?[\d.]+)", response.xpath('//div[@class="shop-map"]/a/@href').get()):
            item["lat"], item["lon"] = coords.groups()
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_days_range(
            DAYS,
            response.xpath('//div[@class="work-time"]//span[@class="open"]/text()').get(),
            response.xpath('//div[@class="work-time"]//span[@class="close"]/text()').get(),
        )
        yield item
