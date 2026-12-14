from scrapy.spiders import SitemapSpider

from locations.structured_data_spider import StructuredDataSpider


class PapaGinosUSSpider(SitemapSpider, StructuredDataSpider):
    name = "papa_ginos_us"
    item_attributes = {"brand": "Papa Gino's", "brand_wikidata": "Q7132333"}
    sitemap_urls = ["https://locations.papaginos.com/robots.txt"]
    sitemap_rules = [(r"com(/\w\w/[-\w]+/(?!catering-)[-\w.]+)\.html$", "parse_sd")]
    drop_attributes = {"name", "image"}
