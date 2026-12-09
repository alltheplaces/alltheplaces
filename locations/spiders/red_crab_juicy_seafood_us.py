from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class RedCrabJuicySeafoodUSSpider(SitemapSpider, StructuredDataSpider):
    name = "red_crab_juicy_seafood_us"
    item_attributes = {"brand": "Red Crab Juicy Seafood", "name": "Red Crab Juicy Seafood"}
    sitemap_urls = ["https://redcrabseafood.com/location-sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+/$", "parse_sd")]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Red Crab Juicy Seafood").removeprefix(" Restaurant")
        apply_category(Categories.RESTAURANT, item)
        item["extras"]["cuisine"] = "seafood"
        yield item
