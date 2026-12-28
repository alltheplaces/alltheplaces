from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.camoufox_spider import CamoufoxSpider
from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
from locations.structured_data_spider import StructuredDataSpider

K_CITYMARKET = {"brand": "K-Citymarket", "brand_wikidata": "Q11868561"}
K_MARKET = {"brand": "K-Market", "brand_wikidata": "Q11868562"}
K_SUPERMARKET = {"brand": "K-Supermarket", "brand_wikidata": "Q5408668"}


class KMarketFISpider(SitemapSpider, StructuredDataSpider, CamoufoxSpider):
    name = "k_market_fi"
    sitemap_urls = ["https://www.k-ruoka.fi/robots.txt"]
    sitemap_follow = ["stores-"]
    sitemap_rules = [("/kauppa/", "parse")]
    wanted_types = ["GroceryStore"]
    custom_settings = DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE | {
        "CONCURRENT_REQUESTS": 2,
    }
    captcha_type = "cloudflare_turnstile"
    captcha_selector_indicating_success = (
        '//*[local-name()="sitemapindex" or local-name()="urlset"]' ' | //script[@type="application/ld+json"]'
    )
    handle_httpstatus_list = [403]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if "/kauppa/k-citymarket-" in response.url:
            item["branch"] = item.pop("name").removeprefix("K-Citymarket ")
            item.update(K_CITYMARKET)
            apply_category(Categories.SHOP_SUPERMARKET, item)
        elif "/kauppa/k-market-" in response.url:
            item["branch"] = item.pop("name").removeprefix("K-Market ")
            item.update(K_MARKET)
            apply_category(Categories.SHOP_CONVENIENCE, item)
        elif "/kauppa/k-supermarket-" in response.url:
            item["branch"] = item.pop("name").removeprefix("K-Supermarket ")
            item.update(K_SUPERMARKET)
            apply_category(Categories.SHOP_SUPERMARKET, item)

        yield item
