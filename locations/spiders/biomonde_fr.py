from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class BiomondeFRSpider(SitemapSpider, StructuredDataSpider):
    name = "biomonde_fr"
    item_attributes = {"brand": "Biomonde", "brand_wikidata": "Q120801927"}
    sitemap_urls = ["https://magasins.biomonde.fr/sitemap.xml"]
    sitemap_rules = [(r"magasins\.biomonde\.fr/[^/]+/[^/]+/[^/]+/[^/]+/?$", "parse")]
    wanted_types = ["GroceryStore"]
    name_is_branch = True

    def post_process_item(self, item, response, ld_data, **kwargs):
        apply_category(Categories.SHOP_SUPERMARKET, item)
        item["extras"]["organic"] = "only"
        yield item
