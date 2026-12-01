import re
from typing import Any, Iterable

from scrapy.http import Response
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class CartierSpider(CrawlSpider, StructuredDataSpider):
    name = "cartier"
    item_attributes = {"brand": "Cartier", "brand_wikidata": "Q538587"}
    allowed_domains = ["stores.cartier.com"]
    start_urls = ["https://stores.cartier.com/"]
    rules = [
        Rule(
            LinkExtractor(
                allow=r"^https://stores\.cartier\.com/(?![a-z]{2}(?:_[a-z]{2})?/)(?!search|permanent-|index\.html)",
            ),
            callback="parse",
            follow=True,
        )
    ]
    wanted_types = ["JewelryStore"]
    name_is_branch = True
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def pre_process_data(self, ld_data: dict, **kwargs: Any) -> None:
        # Split-shift hours are space-separated ("Tu 10:00-13:00 15:00-19:00") and
        # 24-hour days are given as "Mo All Day"; split the former into one rule
        # per range and convert the latter to an explicit range.
        if rules := ld_data.get("openingHours"):
            if isinstance(rules, str):
                rules = [rules]
            fixed = []
            for rule in rules:
                day, _, times = rule.partition(" ")
                if times.lower() == "all day":
                    fixed.append(f"{day} 00:00-24:00")
                elif times.lower() == "closed":
                    fixed.append(rule)
                else:
                    fixed.extend(f"{day} {time_range}" for time_range in times.split(" "))
            ld_data["openingHours"] = fixed

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        item["image"] = None  # same brand-wide image on every boutique page
        if branch := item.get("branch"):
            item["branch"] = re.sub(r"^(boutique\s+cartier|cartier)\s*", "", branch, flags=re.IGNORECASE)
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
