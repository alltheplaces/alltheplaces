from scrapy.spiders import SitemapSpider

from locations.items import set_closed
from locations.structured_data_spider import StructuredDataSpider


class BonchonUSSpider(SitemapSpider, StructuredDataSpider):
    name = "bonchon_us"
    item_attributes = {"brand": "Bonchon Chicken", "brand_wikidata": "Q4941248"}
    drop_attributes = {"facebook"}

    sitemap_urls = ["https://restaurants.bonchon.com/sitemap.xml"]
    sitemap_rules = [(r"/locations/[^/]+/[^/]+/[^/]+$", "parse_sd")]

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").split("Bonchon")[1].strip(" -")

        for suffix in (" (CLOSED)", " - Closed"):
            if item["branch"].endswith(suffix):
                item["branch"] = item["branch"].removesuffix(suffix)
                set_closed(item)
        yield item
