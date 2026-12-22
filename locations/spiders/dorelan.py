from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class DorelanSpider(SitemapSpider, StructuredDataSpider):
    name = "dorelan"
    item_attributes = {"brand": "Dorelan", "brand_wikidata": "Q101407473"}
    sitemap_urls = ["https://www.dorelan.com/sitemap.xml"]
    sitemap_follow = [r"www\.dorelan\.com/sitemap_pages_"]
    sitemap_rules = [(r"www\.dorelan\.com/pages/(dorelan-|miami-flagship-store|flagship-store)", "parse_sd")]
    wanted_types = ["FurnitureStore"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Dorelan ")
        item["image"] = None
        item.pop("country", None)  # source hardcodes addressCountry to IT, even for non-Italian stores
        if 6 <= item["lat"] <= 19 and 35 <= item["lon"] <= 48:  # lat/lon published swapped
            item["lat"], item["lon"] = item["lon"], item["lat"]
        apply_category(Categories.SHOP_BED, item)
        yield item
