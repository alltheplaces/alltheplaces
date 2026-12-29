from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature, set_closed
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class HelzbergDiamondsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "helzberg_diamonds_us"
    item_attributes = {"brand": "Helzberg Diamonds", "brand_wikidata": "Q16995161"}
    sitemap_urls = ["https://www.helzberg.com/sitemap_stores-custom.xml"]
    sitemap_rules = [(r"/stores/[a-z]{2}/[^/]+/[^/]+-\d+$", "parse_sd")]
    wanted_types = ["JewelryStore"]
    name_is_branch = True
    search_for_twitter = False
    drop_attributes = {"facebook", "image"}
    time_format = "%I:%M%p"
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Any:
        if address := item.get("street_address"):
            item["street_address"] = address.removesuffix(" null")
        item["website"] = response.url
        apply_category(Categories.SHOP_JEWELRY, item)
        if item.get("branch") and item["branch"].endswith(" (Permanently Closed)"):
            item["branch"] = item["branch"].removesuffix(" (Permanently Closed)")
            set_closed(item)
        yield item
