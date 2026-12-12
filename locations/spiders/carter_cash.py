from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CarterCashSpider(SitemapSpider, StructuredDataSpider):
    name = "carter_cash"
    item_attributes = {"brand": "Carter-Cash", "brand_wikidata": "Q141690954"}
    # HTML pages and sitemaps are behind a Cloudflare managed challenge (403 without a browser/proxy)
    requires_proxy = True
    sitemap_urls = [
        "https://www.carter-cash.com/sitemap/fr/sitemap-index.xml",
        "https://www.carter-cash.es/sitemap/es/sitemap-index.xml",
        "https://www.carter-cash.it/sitemap/it/sitemap-index.xml",
    ]
    wanted_types = ["LocalBusiness"]

    def sitemap_filter(self, entries: Iterable[dict]) -> Iterable[dict]:
        for entry in entries:
            if "/magasins/" in entry["loc"] and entry["loc"].split("/magasins/")[1]:
                yield entry

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        # addressRegion holds a country code and streetAddress is broken ("fr"); the real street is in the HTML
        ld_data.get("address", {}).pop("addressRegion", None)
        ld_data.get("address", {}).pop("streetAddress", None)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.css("body::attr(data-algolia-store-code)").get()
        item["branch"] = item.pop("name").removeprefix("Carter-Cash ")
        if street := response.xpath('//p[@class="address"]/text()[1]').get():
            item["street_address"] = " ".join(street.split())
        apply_category(Categories.SHOP_CAR_PARTS, item)
        yield item
