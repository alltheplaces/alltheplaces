from typing import Any, Iterable

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import StructuredDataSpider


class OsmowsCASpider(SitemapSpider, StructuredDataSpider):
    name = "osmows_ca"
    item_attributes = {"brand": "Osmow's", "brand_wikidata": "Q115048716"}
    sitemap_urls = ["https://locations.osmows.com/sitemap.xml"]
    sitemap_rules = [
        (
            r"https://locations\.osmows\.com/(?:ab|bc|mb|nb|nl|ns|nt|nu|on|pe|qc|sk|yt)/[^/]+/[^/]+$",
            "parse_sd",
        )
    ]
    drop_attributes = {"name", "twitter", "facebook"}

    def iter_linked_data(self, response: Response) -> Iterable[dict]:
        for ld_obj in LinkedDataParser.iter_linked_data(response):
            if ld_obj.get("credentialSubject"):
                yield ld_obj["credentialSubject"]

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs: Any) -> Iterable[Feature]:
        apply_category(Categories.FAST_FOOD, item)
        yield item
