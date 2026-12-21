from scrapy.spiders import SitemapSpider

from locations.structured_data_spider import StructuredDataSpider


class MyEyeDrSpider(SitemapSpider, StructuredDataSpider):
    name = "my_eye_dr"
    item_attributes = {"brand": "MyEyeDr.", "brand_wikidata": "Q117864710"}
    sitemap_urls = [
        "https://www.myeyedr.com/robots.txt",
    ]
    sitemap_rules = [(r"/locations/[a-z]{2}/[^/]+/[^/]+", "parse_sd")]
