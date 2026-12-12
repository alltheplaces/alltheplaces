from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class IservicesSpider(SitemapSpider, StructuredDataSpider):
    name = "iservices"
    item_attributes = {"brand": "iServices", "brand_wikidata": "Q142414959", "name": "iServices"}
    sitemap_urls = [
        f"https://{domain}/feed/sitemap/sitemap-geral.xml"
        for domain in [
            "iservices.pt",
            "iservices.es",
            "canarias.iservices.es",
            "iservices.fr",
            "iservices.be",
            "iservices.nl",
        ]
    ]
    sitemap_rules = [(r"/(?:lojas|tiendas|magasins|winkels)/[^/]+$", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    drop_attributes = {"facebook"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("iServices ")
        apply_category(Categories.SHOP_MOBILE_PHONE, item)
        yield item
