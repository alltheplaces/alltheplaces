import json
import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

LOCAL_LOCALES = {
    "AT": "de-at",
    "BE": "nl-be",
    "CH": "de-ch",
    "CN": "en-us",
    "HK": "en-us",
    "DE": "de-de",
    "ES": "es-es",
    "FR": "fr-fr",
    "IT": "it-it",
    "KR": "ko-kr",
    "NL": "nl-nl",
    "PL": "pl-pl",
    "SE": "sv-se",
}


class SuitsupplySpider(SitemapSpider, StructuredDataSpider):
    name = "suitsupply"
    item_attributes = {"brand": "Suitsupply", "brand_wikidata": "Q17149142"}
    sitemap_urls = ["https://suitsupply.com/sitemap_index.xml"]
    sitemap_follow = [r"/sitemap/stores/"]
    sitemap_rules = [(r"/en-us/stores/[^/]+$", "parse_sd")]
    wanted_types = ["ClothingStore"]
    name_is_branch = True
    requires_proxy = True  # Cloudflare returns 403 to CI

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if response.xpath('//*[@data-testid="store-detail-opening-hours-trigger-button"][text()="Coming soon"]'):
            return

        locale = LOCAL_LOCALES.get(item["country"], f"en-{item['country'].lower()}")
        if "/brussels-" in response.url:
            locale = "fr-be"
        item["website"] = response.url.replace("en-us", locale)

        hours = re.search(r'openingHours\\",\\"({.+?}})', response.text).group(1)
        rules = json.loads(hours.replace("\\", ""))
        # Only the next 7 dates are listed and "holiday" misses some, so skip hours around Christmas and New Year
        if not any(r["holiday"] or not "01-06" < r["date"][5:] < "12-24" for r in rules.values()):
            item["opening_hours"] = OpeningHours()
            for day, rule in rules.items():
                if rule["closed"]:
                    item["opening_hours"].set_closed(sanitise_day(day))
                else:
                    item["opening_hours"].add_range(sanitise_day(day), rule["open"], rule["close"])

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
