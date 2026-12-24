import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

BRAND_LABEL = re.compile(r"^(?:(?:carter['’]?s|oshkosh(?: b['’]gosh)?)\s+)+|\s+(?:carters|oshkosh)$", re.IGNORECASE)


class CartersUSSpider(SitemapSpider, StructuredDataSpider):
    name = "carters_us"
    item_attributes = {"brand": "Carter's", "brand_wikidata": "Q5047083"}
    requires_proxy = True
    allowed_domains = ["www.carters.com"]
    sitemap_urls = ["https://www.carters.com/sitemap_index.xml"]
    sitemap_follow = ["store-page"]
    sitemap_rules = [(r"^https://www.carters.com/l/\w\w/[^/]+/[^/]+$", "parse_sd")]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        # e.g. "Carter's Carter's Siegen Plaza", "OshKosh B'gosh OshKosh B'gosh Siegen Plaza"
        name = item.pop("name")
        item["branch"] = BRAND_LABEL.sub("", name)
        item["name"] = "Carter's OshKosh" if name.lower().startswith("oshkosh") else "Carter's"

        # Not every page has "openingHours".
        if rules := ld_data.get("openingHours"):
            item["opening_hours"] = OpeningHours()
            for rule in rules:
                item["opening_hours"].add_ranges_from_string(rule)
        # The hours are for the current week. A missing day means a holiday week, so they aren't the regular hours.
        if (oh := item.get("opening_hours")) and len(oh.day_hours) < 7:
            item["opening_hours"] = None

        apply_category(Categories.SHOP_CLOTHES, item)

        yield item
