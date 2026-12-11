from scrapy import Request
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class SkimiumSpider(SitemapSpider, StructuredDataSpider):
    name = "skimium"
    sitemap_urls = ["https://www.skimium.fr/sitemap.xml"]
    sitemap_rules = [(r"/station/[^/]+/?$", "parse_station")]
    search_for_facebook = False
    search_for_twitter = False

    def parse_station(self, response):
        for href in response.xpath('//a[contains(@href, "/magasin/")]/@href').getall():
            yield Request(response.urljoin(href), callback=self.parse_sd)

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SKI_RENTAL, item)
        # Partner shops have no website of their own; the skimium.fr page is
        # only kept for Skimium's own shops.
        if "skimium" not in (item.get("name") or "").lower():
            item.pop("website", None)
        yield item
