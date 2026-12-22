import base64

import chompjs
from scrapy import Request
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.structured_data_spider import StructuredDataSpider


class SkimiumSpider(SitemapSpider, StructuredDataSpider):
    name = "skimium"
    sitemap_urls = ["https://www.skimium.fr/sitemap.xml"]
    sitemap_rules = [(r"/station/[^/]+/?$", "parse_station")]
    search_for_facebook = False
    search_for_twitter = False

    def parse_station(self, response):
        # Shops of the Skiset network are already covered by the skiset spider
        start = response.text.find('"shops":{')
        skiset_shops = set()
        if start != -1:
            shops = chompjs.parse_js_object(response.text[start + len('"shops":') :])
            skiset_shops = {s["shopUrl"] for s in shops.values() if s["trademark"] == "skiset"}
        for href in response.xpath('//a[contains(@href, "/magasin/")]/@href').getall():
            if href.rsplit("/", 1)[-1] in skiset_shops:
                continue
            yield Request(response.urljoin(href), callback=self.parse_sd)

    def post_process_item(self, item, response, ld_data):
        apply_category(Categories.SHOP_SPORTS, item)
        apply_category({"amenity": "ski_rental"}, item)
        # Partner shops have no website of their own; the skimium.fr page is
        # only kept for Skimium's own shops.
        if "skimium" not in (item.get("name") or "").lower():
            item.pop("website", None)
        # The media-resize path embeds the original object key in base64; drop
        # generic placeholder images (media-gallery/.../context/default-shop.jpg)
        image = item.get("image", "")
        if "/media-resize/" in image:
            payload = image.rsplit("/media-resize/", 1)[1]
            decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
            if b"/context/" in decoded.replace(b"\\/", b"/"):
                item.pop("image", None)
        yield item
