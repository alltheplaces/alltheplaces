from typing import Any, Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature


class MeikoGijukuJPSpider(SitemapSpider):
    name = "meiko_gijuku_jp"
    item_attributes = {"brand": "明光義塾", "brand_wikidata": "Q11512003"}
    allowed_domains = ["www.meikogijuku.jp"]
    sitemap_urls = ["https://www.meikogijuku.jp/sitemap.xml"]
    sitemap_rules = [(r"/school/[a-z]+/[a-z-]+/S\d+/?$", "parse")]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[1]
        item["branch"] = response.xpath('//h1/span[@class="text02"]/text()').get()
        postcode, item["addr_full"] = response.xpath('//div[@class="mapText"]/text()').get().split(maxsplit=1)
        item["postcode"] = postcode.removeprefix("〒")
        item["phone"] = response.xpath('//a[@class="number"]/@href').get()
        # Pages without a trailing slash redirect to URLs with ":443"
        item["website"] = response.url.replace(":443/", "/")
        if map_url := response.xpath('//a[@class="map"]/@href').get():
            item["lat"], item["lon"] = parse_qs(urlparse(map_url).query)["query"][0].split(",")
        apply_category(Categories.PREP_SCHOOL, item)
        yield item
