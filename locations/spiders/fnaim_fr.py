import re
from typing import Iterable
from urllib.parse import urlparse

import reverse_geocoder
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.pipelines.check_item_properties import CheckItemPropertiesPipeline


class FnaimFRSpider(Spider):
    name = "fnaim_fr"
    allowed_domains = ["www.fnaim.fr"]
    start_urls = ["https://www.fnaim.fr/4366-agences-immobilieres.htm"]
    # Same France + overseas territory codes as CountryCodeFRPipeline derives from postcodes.
    FRANCE_CODES = {"FR", "GP", "MQ", "GF", "RE", "PM", "YT", "MC", "WF", "PF", "NC", "BL", "MF"}

    def parse(self, response: Response) -> Iterable:
        # The index links region pages only; department/city pages carry a number in their slug.
        for href in response.xpath("//a[contains(@href, '/agences-immobilieres/43-')]/@href").getall():
            if re.search(r"/agences-immobilieres/43-(?!agences\.htm)[a-z-]+\.htm$", href):
                yield response.follow(href, callback=self.parse_region)

    def parse_region(self, response: Response) -> Iterable:
        # Each region page embeds only the first 50 agencies; the listing
        # endpoint accepts a larger page size to return the whole region.
        href = response.xpath("//a[contains(@href, '/43-agences.htm')]/@href").get()
        href = re.sub(r"mp=\d+", "mp=2000", href)
        href = re.sub(r"ip=\d+", "ip=1", href)
        yield response.follow(href, callback=self.parse_listing)

    def parse_listing(self, response: Response) -> Iterable[Feature]:
        # Each agency card carries data the JSON-LD omits: SIRET, own website, activities.
        cards = {}
        for card in response.css("li.agence-vignette"):
            cards[card.attrib["data-id"]] = {
                "siret": card.css("[data-os-siret]::attr(data-os-siret)").get(),
                "website": card.css(".picto.site a::attr(href)").get(),
                "activities": card.css("ul.activites-agence li::text").getall(),
            }
        for ld in LinkedDataParser.iter_linked_data(response):
            if ld.get("@type") != "ItemList":
                continue
            for entry in ld["itemListElement"]:
                item = LinkedDataParser.parse_ld(entry["item"])
                item["ref"] = re.search(r"fnaim\.fr/[a-z-]+/(\d+)/", entry["item"]["url"]).group(1)
                card = cards.get(item["ref"], {})
                if card.get("siret"):
                    item["extras"]["ref:FR:SIRET"] = card["siret"]
                # The fnaim.fr fiche page from JSON-LD is not the agency's website; keep only its own
                # site, and drop malformed values the source publishes (empty host, stray characters).
                website = card.get("website") or ""
                try:
                    url = urlparse(website)
                    valid = url.scheme in ("http", "https") and CheckItemPropertiesPipeline._is_valid_hostname(
                        url.hostname
                    )
                except ValueError:
                    valid = False
                item["website"] = website if valid else None
                # Some records publish latitude/longitude swapped; France (incl. overseas) never has latitude outside this range.
                if (
                    item["lat"] is not None
                    and item["lon"] is not None
                    and (item["lat"] < -22 or item["lat"] > 51.5)
                    and -22 <= item["lon"] <= 51.5
                ):
                    item["lat"], item["lon"] = item["lon"], item["lat"]
                # A few records carry corrupt coordinates abroad; the agency address is French, so only the pin is dropped.
                if (
                    item["lat"] is not None
                    and reverse_geocoder.get((item["lat"], item["lon"]), mode=1, verbose=False)["cc"]
                    not in self.FRANCE_CODES
                ):
                    item["lat"] = item["lon"] = None
                # Agencies doing only property management (no sale activity) are property managers, not estate agents.
                if "Administrateur de biens" in card.get(
                    "activities", []
                ) and "Transaction Vente Achat" not in card.get("activities", []):
                    apply_category(Categories.OFFICE_PROPERTY_MANAGEMENT, item)
                else:
                    apply_category(Categories.OFFICE_ESTATE_AGENT, item)
                yield item
