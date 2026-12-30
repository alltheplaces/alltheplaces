from html import unescape

from scrapy.spiders import SitemapSpider

from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class LoxamFRSpider(SitemapSpider, StructuredDataSpider):
    name = "loxam_fr"
    item_attributes = {"brand": "Loxam", "brand_wikidata": "Q3264407"}
    allowed_domains = ["agence.loxam.fr"]
    sitemap_urls = ["https://agence.loxam.fr/robots.txt"]
    sitemap_follow = ["locationsitemap"]
    sitemap_rules = [("", "parse_sd")]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item, response, ld_data, **kwargs):
        item.pop("image", None)
        item["name"] = unescape(item["name"])
        item["street_address"] = unescape(item["street_address"])
        item["city"] = unescape(item["city"])
        yield item
