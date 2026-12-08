from scrapy.spiders import SitemapSpider

from locations.structured_data_spider import StructuredDataSpider


class BodyMinuteFRSpider(SitemapSpider, StructuredDataSpider):
    name = "body_minute_fr"
    item_attributes = {
        "brand": "Body Minute",
        "brand_wikidata": "Q104972220",
    }
    sitemap_urls = ["https://bodyminute.com/robots.txt"]
    sitemap_urls = ["https://bodyminute.com/institute-sitemap1.xml"]
    allowed_domains = ["bodyminute.com"]
    sitemap_rules = [
        (r"/instituts/[^/]+/$", "parse_sd"),
    ]
