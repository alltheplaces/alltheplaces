import html
from typing import AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import Response
from scrapy.utils.httpobj import urlparse_cached
from scrapy.utils.sitemap import Sitemap

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.spiders.morrisons_gb import set_operator
from locations.structured_data_spider import StructuredDataSpider


def html_decode_dict(obj: dict):
    for k, v in obj.items():
        if isinstance(v, str):
            obj[k] = html.unescape(v)
        elif isinstance(v, dict):
            html_decode_dict(v)


class StonegateGBSpider(StructuredDataSpider):
    name = "stonegate_gb"
    STONEGATE = {"brand": "Stonegate", "brand_wikidata": "Q7619176"}
    wanted_types = ["BarOrPub", "NightClub"]

    # The venue finder is a client side search, so read each venue site's sitemap instead.
    domains = [
        "www.admiral-duncan.co.uk",
        "www.barsandvenues.co.uk",
        "www.barsoho.co.uk",
        "www.beatone.co.uk",
        "www.comptonsofsoho.co.uk",
        "www.core-exeter.co.uk",
        "www.corebar.co.uk",
        "www.craftunionpubs.com",
        "www.dukeofwellingtonsoho.co.uk",
        "www.felsons.co.uk",
        "www.feverbars.co.uk",
        "www.finnegans-wake.co.uk",
        "www.greatlocalpubs.co.uk",
        "www.halfway2heaven.net",
        "www.heritagepubs.co.uk",
        "www.kingsarms-soho.co.uk",
        "www.moomoocheltenham.co.uk",
        "www.pitandpendulum.co.uk",
        "www.popworldparty.co.uk",
        "www.pubsmiths.co.uk",
        "www.retro-bars.co.uk",
        "www.retrobarlondon.co.uk",
        "www.ritasbars.co.uk",
        "www.rosiesclubs.co.uk",
        "www.slugandlettuce.co.uk",
        "www.socialpubandkitchen.co.uk",
        "www.sub89.com",
        "www.tankandpaddle.co.uk",
        "www.the2brewers.com",
        "www.thebrewersmanchester.co.uk",
        "www.thechaptercollection.co.uk",
        "www.theloftbasildon.co.uk",
        "www.thetattershallcastle.co.uk",
        "www.viamanchester.co.uk",
        "www.villagesoho.co.uk",
        "www.walkaboutbars.co.uk",
    ]

    brands = {
        "www.feverbars.co.uk": {"brand": "Fever", "cat": Categories.NIGHTCLUB},
        "www.walkaboutbars.co.uk": {"brand": "Walkabout", "brand_wikidata": "Q7962149", "cat": Categories.PUB},
        "www.beatone.co.uk": {"brand": "Be At One", "brand_wikidata": "Q110016786", "cat": Categories.BAR},
        "www.popworldparty.co.uk": {"brand": "Popworld", "cat": Categories.NIGHTCLUB},
        "www.slugandlettuce.co.uk": {"brand": "Slug and Lettuce", "brand_wikidata": "Q7542224"},
        "www.socialpubandkitchen.co.uk": {"brand": "Social Pub & Kitchen"},
        "www.craftunionpubs.com": {"brand": "Craft Union", "brand_wikidata": "Q124956771"},
        "www.heritagepubs.co.uk": {"brand": "Heritage Pubs"},
    }

    async def start(self) -> AsyncIterator[Request]:
        for domain in self.domains:
            yield Request(f"https://{domain}/sitemap.xml", callback=self.parse_sitemap_index)

    def parse_sitemap_index(self, response: Response) -> Iterable[Request]:
        venue_sitemaps = [entry["loc"] for entry in Sitemap(response.body) if "/venue-" in entry["loc"]]
        if venue_sitemaps:
            for url in venue_sitemaps:
                yield Request(url, callback=self.parse_venue_sitemap)
        else:
            yield Request(f"https://{urlparse_cached(response).netloc}/", callback=self.parse_sd)

    def parse_venue_sitemap(self, response: Response) -> Iterable[Request]:
        if urls := [entry["loc"] for entry in Sitemap(response.body)]:
            yield Request(min(urls, key=len), callback=self.parse_sd)

    def pre_process_data(self, ld_data: dict, **kwargs):
        html_decode_dict(ld_data)

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        set_operator(self.STONEGATE, item)

        brand = self.brands.get(urlparse_cached(response).netloc, {})

        item["brand"] = brand.get("brand")
        item["brand_wikidata"] = brand.get("brand_wikidata")
        if cat := brand.get("cat"):
            apply_category(cat, item)
        elif ld_data.get("@type") == "NightClub":
            apply_category(Categories.NIGHTCLUB, item)
        else:
            apply_category(Categories.PUB, item)

        yield item
