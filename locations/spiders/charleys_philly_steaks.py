import html
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class CharleysPhillySteaksSpider(SitemapSpider, StructuredDataSpider, PlaywrightSpider):
    name = "charleys_philly_steaks"
    item_attributes = {"brand": "Charleys Philly Steaks", "brand_wikidata": "Q1066777"}
    sitemap_urls = ["https://www.charleys.com/robots.txt"]
    sitemap_follow = ["locations"]
    sitemap_rules = [(r"/locations/([^/]+)/$", "parse")]
    wanted_types = ["Restaurant"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"USER_AGENT": BROWSER_DEFAULT}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["image"] = None
        if item.get("name"):
            item["branch"] = html.unescape(item.pop("name"))
        item["website"] = response.url.split("?", 1)[0]
        apply_category(Categories.FAST_FOOD, item)

        yield item
