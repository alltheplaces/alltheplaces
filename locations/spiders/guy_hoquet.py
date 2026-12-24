from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider


class GuyHoquetSpider(SitemapSpider, StructuredDataSpider):
    name = "guy_hoquet"
    item_attributes = {"brand": "Guy Hoquet", "brand_wikidata": "Q25383970", "name": "Guy Hoquet"}
    allowed_domains = ["www.guy-hoquet.com"]  # The Québec page redirects to a separate site
    sitemap_urls = ["https://www.guy-hoquet.com/sitemaps/agences.xml"]
    sitemap_rules = [(r"/agence/[^/]+$", "parse_sd")]
    wanted_types = ["RealEstateAgent"]

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rsplit("/", 1)[-1]
        item["branch"] = item.pop("name").removeprefix("Guy Hoquet ")
        # The brand's Facebook page and logo stand in where an agency has none of its own
        if item.get("facebook") == "https://www.facebook.com/guyhoquetimmobilier/":
            item["facebook"] = None
        if "b6fd272a617d95be38a05b15f1e890d7b55acde1" in item["image"]:
            item["image"] = None
        apply_category(Categories.OFFICE_ESTATE_AGENT, item)
        yield item
