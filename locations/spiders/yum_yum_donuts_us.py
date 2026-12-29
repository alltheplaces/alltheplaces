from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class YumYumDonutsUSSpider(SitemapSpider, StructuredDataSpider):
    name = "yum_yum_donuts_us"
    item_attributes = {"brand": "Yum Yum Donuts", "brand_wikidata": "Q8061011"}
    sitemap_urls = ["https://locations.yumyumdonuts.com/sitemap.xml"]
    sitemap_rules = [(r"/california/[^/]+/\d+-[^/]+/$", "parse_sd")]
    wanted_types = ["Restaurant"]
    drop_attributes = {"image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["website"] = response.url
        if item.get("facebook") == "https://www.facebook.com/yydonuts":
            item["facebook"] = None  # The brand's page, not the shop's
        if not item.get("opening_hours"):
            rules = ld_data["openingHoursSpecification"]
            if len(rules) == 7 and all(rule["opens"] == rule["closes"] == "00:00:00" for rule in rules):
                item["opening_hours"] = "24/7"
        apply_category(Categories.FAST_FOOD, item)
        yield item
