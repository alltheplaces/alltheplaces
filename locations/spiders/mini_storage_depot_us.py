from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class MiniStorageDepotUSSpider(SitemapSpider, StructuredDataSpider, PlaywrightSpider):
    name = "mini_storage_depot_us"
    item_attributes = {"brand": "Mini Storage Depot", "brand_wikidata": "Q112833014"}
    sitemap_urls = ["https://www.ministoragedepot.com/sitemap.xml"]
    sitemap_rules = [(r"https://www.ministoragedepot.com/storage-locations/[^/]+/[^/]+/[^/]+", "parse_sd")]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT, "ROBOTSTXT_OBEY": False} | DEFAULT_PLAYWRIGHT_SETTINGS

    def post_process_item(self, item, response, ld_data, **kwargs):
        item["branch"] = item.pop("name").removeprefix("Mini Storage Depot - ")
        apply_category(Categories.SHOP_STORAGE_RENTAL, item)
        yield item
