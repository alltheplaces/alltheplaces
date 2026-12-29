from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class TumbledryINSpider(SitemapSpider, StructuredDataSpider):
    name = "tumbledry_in"
    item_attributes = {"brand": "Tumbledry Laundry & Dry Clean", "brand_wikidata": "Q126900673"}
    sitemap_urls = ["https://tumbledry.in/sitemap_index.xml"]
    sitemap_follow = [r"stores-sitemap"]
    sitemap_rules = [(r"/store-locations/[^/]+/$", "parse_sd")]
    drop_attributes = {"phone"}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Tumbledry Laundry & Dry Clean Store - ")
        item["image"] = None
        apply_category(Categories.SHOP_LAUNDRY, item)
        yield item
