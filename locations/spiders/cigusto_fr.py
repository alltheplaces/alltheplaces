import os

from scrapy.spiders import SitemapSpider
from scrapy_camoufox.page import PageMethod

from locations.camoufox_spider import CamoufoxSpider
from locations.categories import Categories, apply_category
from locations.settings import DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE
from locations.structured_data_spider import StructuredDataSpider


class CigustoFRSpider(SitemapSpider, StructuredDataSpider, CamoufoxSpider):
    name = "cigusto_fr"
    item_attributes = {"brand": "Cigusto", "brand_wikidata": "Q120785690"}
    sitemap_urls = ["https://www.cigusto.com/sitemap.xml"]
    sitemap_rules = [("/magasins/magasin-", "parse_sd")]
    use_zyte = bool(os.environ.get("ZYTE_API_KEY"))
    if not use_zyte:
        custom_settings = DEFAULT_CAMOUFOX_SETTINGS_FOR_CLOUDFLARE_TURNSTILE | {"CAMOUFOX_MAX_PAGES_PER_CONTEXT": 1}
        handle_httpstatus_list = [403]

    def _parse_sitemap(self, response):
        for request in super()._parse_sitemap(response):
            if self.use_zyte:
                request.meta["zyte_api"] = {"browserHtml": True, "geolocation": "FR"}
            else:
                request.meta["camoufox_page_goto_kwargs"] = {"timeout": 90000}
                request.meta["camoufox_page_methods"] = [
                    PageMethod(
                        "wait_for_selector", 'script[type="application/ld+json"]', state="attached", timeout=90000
                    )
                ]
            yield request

    def post_process_item(self, item, response, ld_data, **kwargs):
        # NSI has exactly one Cigusto entry (only covering "fx", the legacy
        # code for Metropolitan France that the location matcher does not
        # alias to "fr"), so apply the category directly rather than relying
        # on NSI location matching.
        apply_category(Categories.SHOP_E_CIGARETTE, item)
        yield item
