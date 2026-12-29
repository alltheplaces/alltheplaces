from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class AdoptParfumsSpider(SitemapSpider, StructuredDataSpider):
    name = "adopt_parfums"
    item_attributes = {"brand": "Adopt'", "brand_wikidata": "Q104649177"}
    sitemap_urls = ["https://www.adopt.com/fr/sitemap/sitemap.xml"]
    sitemap_rules = [("/store-locator/", "parse_sd")]
    wanted_types = ["Store"]
    drop_attributes = ["facebook"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["branch"] = item.pop("name", "").removeprefix("Adopt Parfums ")
        if country := (item.get("country") or "").lower():
            for link in response.xpath('//link[@rel="alternate"][@hreflang][@href]'):
                if link.attrib["hreflang"].lower().endswith(f"-{country}"):
                    item["website"] = link.attrib["href"]
                    break
        apply_category(Categories.SHOP_PERFUMERY, item)
        yield item
