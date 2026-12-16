from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TerranovaSpider(SitemapSpider, StructuredDataSpider):
    name = "terranova"
    item_attributes = {"brand": "Terranova", "brand_wikidata": "Q93585264"}
    sitemap_urls = ["https://store.terranovastyle.com/sitemap.xml"]
    sitemap_rules = [("/en/", "parse_sd")]
    wanted_types = ["ClothingStore"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        if item.get("country") in ("FR", "ES"):
            language = item["country"].lower()
            if website := response.xpath(f'//link[@rel="alternate"][@hreflang="{language}"]/@href').get():
                item["website"] = website
        yield item
