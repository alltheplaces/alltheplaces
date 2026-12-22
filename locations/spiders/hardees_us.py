import html
import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class HardeesUSSpider(SitemapSpider, StructuredDataSpider):
    name = "hardees_us"
    item_attributes = {"brand": "Hardee's", "brand_wikidata": "Q1585088"}
    sitemap_urls = ["https://locations.hardees.com/sitemap.xml"]
    sitemap_rules = [(r"com/\w\w/[^/]+/[^/]+/$", "parse")]
    drop_attributes = {"facebook", "twitter"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["street_address"] = html.unescape(item["street_address"])
        item["city"] = html.unescape(item["city"])
        item.pop("name", None)
        if ref := re.search(r"\bHardee's\s+(\d+)\b", response.text):
            item["ref"] = ref.group(1)

        apply_category(Categories.FAST_FOOD, item)

        services = [
            service.rsplit("store_feature_", 1)[-1].lower()
            for service in response.xpath('//*[contains(@class, "store_feature_")]/@class').getall()
        ]
        apply_yes_no(Extras.WIFI, item, "wifi" in services)
        apply_yes_no(Extras.DRIVE_THROUGH, item, "drivethru" in services)

        yield item
