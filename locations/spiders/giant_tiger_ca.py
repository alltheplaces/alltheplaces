from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class GiantTigerCASpider(SitemapSpider, StructuredDataSpider):
    name = "giant_tiger_ca"
    item_attributes = {"brand": "Giant Tiger", "brand_wikidata": "Q5558429"}
    sitemap_urls = ["https://stores.gianttiger.com/robots.txt"]
    sitemap_rules = [(r"^https://stores\.gianttiger\.com/(?!fr/)[a-z]{2}/[^/]+/[^/]+-(\d+)\.html$", "parse_sd")]
    wanted_types = ["DepartmentStore"]
    drop_attributes = {"image"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item.pop("name", None)
        apply_category(Categories.SHOP_DEPARTMENT_STORE, item)
        yield item
