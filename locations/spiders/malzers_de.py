from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class MalzersDESpider(SitemapSpider, StructuredDataSpider):
    name = "malzers_de"
    item_attributes = {"brand": "Malzers", "brand_wikidata": "Q19278095"}
    sitemap_urls = ["https://malzers.de/sitemap.xml"]
    sitemap_follow = [r"sitemap=stores"]
    sitemap_rules = [(r"/filialen/[^/]+/\d+-malzers", "parse_sd")]
    wanted_types = ["LocalBusiness"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1].split("-", 1)[0]
        item["branch"] = item.pop("name").removeprefix("MALZERS Backstube").removeprefix(" im ").strip() or None
        if item.get("facebook") == "https://www.facebook.com/malzers":
            item["facebook"] = None  # The brand's page, not the shop's
        if item.get("postcode") and ld_data.get("description"):
            item["city"] = ld_data["description"].rsplit(item["postcode"] + " ", 1)[-1]
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
