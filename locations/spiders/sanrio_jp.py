import json

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.linked_data_parser import LinkedDataParser


class SanrioJPSpider(SitemapSpider):
    name = "sanrio_jp"
    item_attributes = {"name": "Sanrio", "brand": "Sanrio", "brand_wikidata": "Q1136885"}
    sitemap_urls = ["https://stores.sanrio.co.jp/sitemap.xml"]
    sitemap_rules = [(r"\.co\.jp/\d+$", "parse")]

    def parse(self, response):
        # The page's schema.org @graph also holds lists of events, which StructuredDataSpider can't parse
        ld_data = json.loads(response.xpath('//script[contains(text(), "credentialSubject")]/text()').get())
        item = LinkedDataParser.parse_ld(ld_data["credentialSubject"])
        item["ref"] = item["website"] = response.url
        item["branch"] = item.pop("name").removeprefix("Sanrio ").removesuffix("店")
        if item["branch"].startswith("SANRIO CAFE"):
            apply_category(Categories.CAFE, item)
        else:
            apply_category(Categories.SHOP_GIFT, item)
        yield item
