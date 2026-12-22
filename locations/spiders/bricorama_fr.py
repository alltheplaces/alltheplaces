import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider

STORE_URL_RE = re.compile(r"^https://www\.bricorama\.fr/magasin/[^/]+/(\d+)$")


class BricoramaFRSpider(SitemapSpider, StructuredDataSpider, PlaywrightSpider):
    name = "bricorama_fr"
    item_attributes = {"brand": "Bricorama", "brand_wikidata": "Q2925146"}
    # Cloudflare challenges plain requests on every page, a browser gets through like bricomarche_fr.
    # Most sitemap entries are former stores that redirect to the locator, the home page or
    # bricomarche.com (already covered by bricomarche_fr), so the store count is far below the sitemap.
    sitemap_urls = ["https://www.bricorama.fr/sitemap/Store-BR-fr-EUR"]
    sitemap_rules = [(r"/magasin/[^/]+/\d+$", "parse_sd")]
    wanted_types = ["HomeAndConstructionBusiness"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        ld_data["openingHoursSpecification"] = None  # Malformed and out of sync with HTML

    def post_process_item(self, item: Feature, response: TextResponse, ld_data: dict, **kwargs) -> Iterable[Feature]:
        # Some links redirect to the generic "/magasins" store locator
        # or the home page (a delisted store), or to a rebranded store on
        # the sibling Bricomarché site (same corporate group, shared
        # JSON-LD template). Only keep items that landed on a genuine
        # Bricorama store URL.
        match = STORE_URL_RE.search(response.url)
        if not match:
            return

        # The JSON-LD "@id"/name-derived ref is not guaranteed unique
        # across stores; use the numeric store code from the URL instead.
        item["ref"] = match.group(1)

        item["branch"] = item.pop("name").removeprefix("Bricorama ")
        if postcode := item.get("postcode"):
            item["postcode"] = str(postcode).zfill(5)
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item
