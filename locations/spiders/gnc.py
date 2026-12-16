from scrapy.spiders import SitemapSpider

from locations.items import set_temporarily_closed
from locations.structured_data_spider import StructuredDataSpider


class GncSpider(SitemapSpider, StructuredDataSpider):
    name = "gnc"
    item_attributes = {"brand": "GNC", "brand_wikidata": "Q4808595"}
    # Limit the requests waiting on the five-second delay when the crawl stops.
    custom_settings = {"CONCURRENT_REQUESTS": 2, "DOWNLOAD_DELAY": 5}
    sitemap_urls = ("https://stores.gnc.com/sitemap.xml",)
    sitemap_rules = [(r"^https://stores.gnc.com/all-stores-[^/]+/[^/]+/[^/]+$", "parse_sd")]
    wanted_types = ["HobbyShop"]
    drop_attributes = {"image", "twitter"}

    def post_process_item(self, item, response, ld_data, **kwargs):
        if item["name"].startswith("GNC - TEMPORARILY CLOSED "):
            item["name"] = item["name"].replace(" - TEMPORARILY CLOSED ", " ", 1)
            set_temporarily_closed(item)
        yield item
