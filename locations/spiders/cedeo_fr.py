import gzip

from scrapy.http import Response, TextResponse
from scrapy.spiders import SitemapSpider

from locations.items import Feature
from locations.structured_data_spider import StructuredDataSpider
from locations.user_agents import BROWSER_DEFAULT


class CedeoFRSpider(SitemapSpider, StructuredDataSpider):
    name = "cedeo_fr"
    # Default pacing triggered 403s; serial five-second requests recovered the missing pages.
    custom_settings = {
        "USER_AGENT": BROWSER_DEFAULT,
        "DOWNLOAD_DELAY": 5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "RANDOMIZE_DOWNLOAD_DELAY": False,
        # Agency pages fail through Zyte when our User-Agent is forwarded.
        "ZYTE_API_SKIP_HEADERS": ["Cookie", "User-Agent"],
    }
    requires_proxy = True
    item_attributes = {"brand": "CEDEO", "brand_wikidata": "Q137972079"}
    sitemap_urls = ["https://www.cedeo.fr/agences.xml"]
    sitemap_rules = [(r"/infos-agence/[\w-]+-(\d+)$", "parse_sd")]
    search_for_facebook = False
    name_is_branch = True
    # JSON-LD merges two dated weeks, losing closures and conflicting hours.
    drop_attributes = {"opening_hours"}

    def _get_sitemap_body(self, response: Response) -> bytes | None:
        # Scrapy classifies this gzip payload as XML and skips its gzip handling.
        if response.body.startswith(b"\x1f\x8b"):
            return gzip.decompress(response.body)
        return super()._get_sitemap_body(response)

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs):
        # Coordinates are on the business itself, not under "geo"
        item["lat"] = ld_data["latitude"]
        item["lon"] = ld_data["longitude"]
        yield item
