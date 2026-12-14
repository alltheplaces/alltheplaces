import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class ViasanteFRSpider(SitemapSpider, StructuredDataSpider):
    name = "viasante_fr"
    item_attributes = {"brand": "VIASANTÉ Mutuelle"}
    sitemap_urls = ["https://www.viasante.fr/store-sitemap.xml"]
    sitemap_rules = [(r"/nos-agences/", "parse_sd")]
    wanted_types = ["LocalBusiness"]
    name_is_branch = True
    # Phone numbers are national hotlines shared by every agency of a brand,
    # and social/image links are the brand's generic pages.
    drop_attributes = {"phone", "facebook", "twitter", "image"}

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        item["lat"] = response.css("div[data-lat]::attr(data-lat)").get()
        item["lon"] = response.css("div[data-lat]::attr(data-lng)").get()
        item["street_address"] = response.css(".esto-store-address-street-name ::text").get()
        item["postcode"] = response.css(".esto-store-address-zip-code ::text").get()
        item["city"] = response.css(".esto-store-address-city ::text").get()

        # Agencies branded AG2R La Mondiale (same group) are partner locations.
        if item["ref"].startswith("ag2r-la-mondiale"):
            item["brand"] = "AG2R La Mondiale"
            item["brand_wikidata"] = "Q292228"
            item["name"] = item["brand"]
        else:
            item["name"] = self.item_attributes["brand"]
        # The JSON-LD name keeps HTML entities (e.g. &#8211;) until a later pipeline unescapes them.
        item["branch"] = re.sub(
            r"^(?:&#\d+;|[\s\-–—:])+",
            "",
            item["branch"].removeprefix("VIASANTÉ Mutuelle").removeprefix("AG2R LA MONDIALE"),
        )

        apply_category(Categories.OFFICE_INSURANCE, item)
        yield item
