from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature


class EnaJPSpider(SitemapSpider):
    name = "ena_jp"
    item_attributes = {"brand": "ena", "brand_wikidata": "Q11198307"}
    allowed_domains = ["www.ena.co.jp"]
    sitemap_urls = ["https://www.ena.co.jp/wp-sitemap-posts-rooms-1.xml"]
    sitemap_rules = [(r"/rooms/[^/]+/$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.xpath('//link[@rel="shortlink"]/@href').get().split("?p=")[1]
        # Some titles add the former name, e.g. "ena看護新宿（旧ena新セミ新宿校）"
        item["branch"] = response.xpath("//title/text()").get().split("|")[0].split("（旧")[0].removeprefix("ena")
        postcode, item["addr_full"] = response.xpath('//dt[text()="住所"]/following-sibling::dd/p/text()').getall()
        item["postcode"] = postcode.removeprefix("〒")
        item["email"] = response.xpath('//dt[text()="E-mail"]/following-sibling::dd/p/text()').get()
        item["lat"] = response.xpath('//div[@class="marker"]/@data-lat').get()
        item["lon"] = response.xpath('//div[@class="marker"]/@data-lng').get()
        item["website"] = response.url
        apply_category(Categories.PREP_SCHOOL, item)
        yield item
