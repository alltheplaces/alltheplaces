from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class CarlsJrUSSpider(SitemapSpider, StructuredDataSpider):
    name = "carls_jr_us"
    item_attributes = {"brand": "Carl's Jr.", "brand_wikidata": "Q1043486"}
    sitemap_urls = ["https://locations.carlsjr.com/robots.txt"]
    sitemap_rules = [(r"^https://locations\.carlsjr\.com/[a-z]{2}/[^/]+/[^/]+/?$", "parse")]
    wanted_types = ["FastFoodRestaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["ref"].split("/")[-1]
        for variable, extra in [("wifiFlag", Extras.WIFI), ("driveThru", Extras.DRIVE_THROUGH)]:
            value = response.xpath("//script/text()").re_first(r"let " + variable + r'\s*=\s*"([^"]*)"')
            if value is not None:
                apply_yes_no(extra, item, value not in ("N", ""))

        apply_category(Categories.FAST_FOOD, item)
        yield item
