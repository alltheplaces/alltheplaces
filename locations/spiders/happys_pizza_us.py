import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

HOURS_RE = re.compile(
    r"((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*(?:\s*-\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*)?:\s*"
    r"\d{1,2}(?::\d{2})?\s*(?:am|pm)\s*-\s*\d{1,2}(?::\d{2})?\s*(?:am|pm))"
)


class HappysPizzaUSSpider(SitemapSpider, StructuredDataSpider):
    name = "happys_pizza_us"
    item_attributes = {"brand": "Happy's Pizza", "brand_wikidata": "Q5652393"}
    sitemap_urls = ["https://www.happyspizza.com/robots.txt"]
    sitemap_rules = [
        (r"/locations/[^/]+$", "parse_sd"),
        (r"/locations/[^/]+/contact$", "parse_sd"),
    ]
    wanted_types = ["Restaurant"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if response.url.endswith("/locations/flint-fenton-rd"):
            return
        item["branch"] = item.pop("name").removeprefix("Happy's Pizza").strip("- ")
        item["lat"] = response.xpath('//div[contains(@class, "inlineMap")]/@data-lat').get()
        item["lon"] = response.xpath('//div[contains(@class, "inlineMap")]/@data-lng').get()
        item["image"] = None
        if hours := HOURS_RE.findall(response.text):
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(" ".join(hours))
        apply_category(Categories.RESTAURANT, item)
        yield item
