from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class HaggenSpider(SitemapSpider, StructuredDataSpider):
    name = "haggen"
    item_attributes = {"brand": "Haggen", "brand_wikidata": "Q5638683"}
    allowed_domains = ["haggen.com"]
    sitemap_urls = ["https://local.haggen.com/sitemap.xml"]
    sitemap_rules = [("", "parse_sd")]
    wanted_types = ["GroceryStore"]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item.pop("image", None)  # Generic brand image, not per-location
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
