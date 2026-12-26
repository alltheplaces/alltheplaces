import datetime
from typing import Any, AsyncIterator, Iterable
from urllib.parse import parse_qs, urlparse

from scrapy import Request
from scrapy.http import TextResponse
from scrapy.utils.gz import gunzip, gzip_magic_number
from scrapy.utils.sitemap import Sitemap

from locations.items import Feature
from locations.storefinders.yext import YextSpider


class LushSpider(YextSpider):
    name = "lush"
    item_attributes = {"brand": "Lush", "brand_wikidata": "Q1585448"}
    requires_proxy = True
    api_key = "4f2cd9fa908385f9651911bbf9d6b2ff"

    shop_urls: dict[str, str]
    sitemaps_remaining: int

    async def start(self) -> AsyncIterator[Request]:
        self.shop_urls = {}
        yield Request(
            "https://www.lush.com/sitemap-index.xml.gz",
            callback=self.parse_sitemap_index,
            errback=self.start_locations,
        )

    def parse_sitemap_index(self, response: TextResponse) -> Iterable[Request]:
        sitemaps = [
            entry["loc"] for entry in Sitemap(gunzip(response.body) if gzip_magic_number(response) else response.body)
        ]
        self.sitemaps_remaining = len(sitemaps)
        if not sitemaps:
            yield from self.start_locations()
        for url in sitemaps:
            yield Request(url, callback=self.parse_sitemap, errback=self.sitemap_done)

    def parse_sitemap(self, response: TextResponse) -> Iterable[Request]:
        for entry in Sitemap(gunzip(response.body) if gzip_magic_number(response) else response.body):
            url = entry["loc"]
            if "/shops/" in url and (ref := parse_qs(urlparse(url).query).get("id")):
                self.shop_urls[ref[0]] = url
        yield from self.sitemap_done()

    def sitemap_done(self, failure=None) -> Iterable[Request]:
        self.sitemaps_remaining -= 1
        if self.sitemaps_remaining == 0:
            yield from self.start_locations()

    def start_locations(self, failure=None) -> Iterable[Request]:
        if not self.api_version:
            self.api_version = datetime.datetime.now().strftime("%Y%m%d")
        yield self.make_request(0)

    def parse_item(self, item: Feature, location: dict, **kwargs: Any) -> Iterable[Feature]:
        item["website"] = self.shop_urls.get(item["ref"])
        yield item
