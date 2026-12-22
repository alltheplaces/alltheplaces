from urllib.parse import urlparse

from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class BiomondeFRSpider(SitemapSpider, StructuredDataSpider):
    name = "biomonde_fr"
    item_attributes = {"brand": "Biomonde", "brand_wikidata": "Q120801927"}
    sitemap_urls = ["https://magasins.biomonde.fr/sitemap.xml"]
    sitemap_rules = [(r"magasins\.biomonde\.fr/[^/]+/[^/]+/[^/]+/[^/]+/?$", "parse")]
    wanted_types = ["GroceryStore"]
    name_is_branch = True

    def post_process_item(self, item, response, ld_data, **kwargs):
        apply_category(Categories.SHOP_SUPERMARKET, item)
        item["extras"]["organic"] = "only"
        if website := response.xpath(
            '//div[contains(concat(" ", normalize-space(@class), " "), " b-infos__action ")]'
            '[.//i[contains(concat(" ", normalize-space(@class), " "), " icon-globe ")]]'
            '//a[contains(concat(" ", normalize-space(@class), " "), " b-infos__action-label ")]/@href'
        ).get():
            parsed = urlparse(website)
            is_homepage = parsed.path in ("", "/") and parsed.netloc.endswith(
                ("biomonde.fr", "facebook.com", "x.com", "twitter.com", "instagram.com")
            )
            if "@" not in website and "login" not in parsed.path and not is_homepage:
                item["website"] = website
        if item.get("facebook") == "https://www.facebook.com/biomondecooperative":
            item["facebook"] = None
        yield item
