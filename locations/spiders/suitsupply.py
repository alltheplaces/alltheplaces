from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider

LOCAL_LOCALES = {
    "CN": "en-us",
    "HK": "en-us",
    "DE": "de-de",
    "ES": "es-es",
    "FR": "fr-fr",
    "IT": "it-it",
    "KR": "ko-kr",
    "NL": "nl-nl",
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
    # Cloudflare returns 403 when Scrapy's default Accept-Encoding (br, zstd) is sent
    custom_settings = {"DEFAULT_REQUEST_HEADERS": {"Accept-Encoding": "gzip, deflate"}}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        locale = LOCAL_LOCALES.get(item["country"], f"en-{item['country'].lower()}")
        item["website"] = response.url.replace("en-us", locale)

        item["opening_hours"] = OpeningHours()
        for day in DAYS_FULL:
            hours = response.xpath(f'//*[@data-testid="store-detail-opening-hours-time-{day.lower()}"]/text()').get()
            item["opening_hours"].add_ranges_from_string(f"{day} {hours}")

        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
