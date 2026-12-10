from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class PalmBeachTanUSSpider(SitemapSpider, StructuredDataSpider):
    name = "palm_beach_tan_us"
    item_attributes = {"brand": "Palm Beach Tan", "brand_wikidata": "Q64027086"}
    sitemap_urls = ["https://palmbeachtan.com/sitemap-locations.xml"]
    sitemap_rules = [(r"https://palmbeachtan.com/locations/[^/]+/[a-z0-9-]+", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    time_format = "%H:%M:%S"
    drop_attributes = {"facebook"}
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Any:
        item["branch"] = item.pop("name").removeprefix("Palm Beach Tan ")
        apply_category(Categories.SHOP_BEAUTY, item)
        yield item
