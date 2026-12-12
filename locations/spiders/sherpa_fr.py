# Store pages publish base weekly hours plus seasonal rules (validFrom/validThrough,
# e.g. winter Sat/Sun 08:00-19:30 without lunch break). Only the base weekly hours are
# kept: OSM opening_hours cannot express date ranges, so seasonal variants are dropped.
from typing import Any

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class SherpaFRSpider(SitemapSpider, StructuredDataSpider):
    name = "sherpa_fr"
    item_attributes = {"brand": "Sherpa", "brand_wikidata": "Q3481967"}
    sitemap_urls = ["https://www.sherpa.net/sitemap.xml"]
    sitemap_rules = [(r"/magasins/", "parse_sd")]
    wanted_types = ["GroceryStore"]
    requires_proxy = True

    def pre_process_data(self, ld_data: dict, **kwargs: Any) -> None:
        # Drop seasonal rules (validFrom/validThrough), keep the base weekly hours
        ld_data["openingHoursSpecification"] = [
            spec
            for spec in ld_data.get("openingHoursSpecification", [])
            if "validFrom" not in spec and "validThrough" not in spec
        ]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Any:
        # Brand-level social accounts shared by most stores, not branch-specific
        if item.get("facebook") == "https://www.facebook.com/sherpa.supermarche":
            item["facebook"] = None
        item["twitter"] = None
        apply_category(Categories.SHOP_CONVENIENCE, item)
        yield item
