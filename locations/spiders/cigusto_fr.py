from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class CigustoFRSpider(SitemapSpider, StructuredDataSpider):
    name = "cigusto_fr"
    item_attributes = {"brand": "Cigusto", "brand_wikidata": "Q120785690"}
    sitemap_urls = ["https://www.cigusto.com/sitemap.xml"]
    # The store list also includes Point Smoke shops, which aren't Cigusto unless branded "by Cigusto"
    sitemap_rules = [("/magasins/magasin-.*cigusto", "parse_sd")]
    drop_attributes = {"image"}  # Always a placeholder

    # Store pages are behind a Cloudflare challenge that the plain proxy doesn't get through
    def _parse_sitemap(self, response):
        for request in super()._parse_sitemap(response):
            request.meta["zyte_api"] = {"browserHtml": True, "geolocation": "FR"}
            yield request

    def post_process_item(self, item, response, ld_data, **kwargs):
        # NSI has exactly one Cigusto entry (only covering "fx", the legacy
        # code for Metropolitan France that the location matcher does not
        # alias to "fr"), so apply the category directly rather than relying
        # on NSI location matching.
        apply_category(Categories.SHOP_E_CIGARETTE, item)
        yield item
