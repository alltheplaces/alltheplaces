from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class EraImmobilierFRSpider(SitemapSpider, StructuredDataSpider):
    name = "era_immobilier_fr"
    item_attributes = {"brand": "ERA", "brand_wikidata": "Q121496901", "name": "ERA Immobilier"}
    allowed_domains = ["www.eraimmobilier.com"]
    sitemap_urls = ["https://www.eraimmobilier.com/sitemap/sitemap_silo_fiches_agences.xml"]
    sitemap_rules = [(r"/agence-immobiliere-[^/]+-(\d+)$", "parse_sd")]
    wanted_types = ["RealEstateAgent"]
    time_format = "%H:%M:%S"
    name_is_branch = True
    # Pages without their own image/Facebook fall back to the national brand logo/footer link.
    search_for_image = False
    search_for_facebook = False

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        if "erafrance" in (item.get("facebook") or "").lower():
            item["facebook"] = None
        if twitter := item.get("twitter"):
            twitter = twitter.strip(" /")
            item["twitter"] = None if twitter.lower() in {"erafrance", "home", "share"} else twitter
        apply_category(Categories.OFFICE_ESTATE_AGENT, item)
        yield item
