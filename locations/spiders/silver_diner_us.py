from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SilverDinerUSSpider(SitemapSpider, StructuredDataSpider):
    name = "silver_diner_us"
    item_attributes = {"brand": "Silver Diner", "brand_wikidata": "Q7516006"}
    sitemap_urls = ["https://locations.silverdiner.com/robots.txt"]
    sitemap_rules = [(r"/restaurant-\d+\.html$", "parse")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"name", "image"}

    def post_process_item(self, item: Feature, response, ld_data: dict, **kwargs):
        apply_category(Categories.RESTAURANT, item)
        yield item
