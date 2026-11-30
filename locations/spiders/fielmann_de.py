from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class FielmannDESpider(SitemapSpider, StructuredDataSpider):
    name = "fielmann_de"
    item_attributes = {"brand": "Fielmann", "brand_wikidata": "Q457822"}
    sitemap_urls = [
        "https://www.fielmann.de/de-de/stores-details01.xml",
    ]
    sitemap_rules = [("", "parse_sd")]

    def post_process_item(self, item, response, ld_data):
        item["name"] = item["image"] = None
        item["phone"] = ld_data["contactPoint"]["telephone"]
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
