from scrapy.spiders import SitemapSpider

from locations.structured_data_spider import StructuredDataSpider


class GenghisGrillUSSpider(SitemapSpider, StructuredDataSpider):
    name = "genghis_grill_us"
    item_attributes = {
        "brand_wikidata": "Q29470710",
        "brand": "Genghis Grill",
    }
    sitemap_urls = ["https://genghisgrill.com/sitemap.xml"]
    sitemap_rules = [(r"https://genghisgrill.com/locations/[^/]+/[^/]+/[^/]+/", "parse_sd")]
