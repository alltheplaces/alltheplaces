import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class FnaimFRSpider(Spider):
    name = "fnaim_fr"
    allowed_domains = ["www.fnaim.fr"]
    start_urls = [
        "https://www.fnaim.fr/agences-immobilieres/43-auvergne-rhone-alpes.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-bourgogne-franche-comte.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-bretagne.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-centre-val-de-loire.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-corse.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-drom.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-grand-est.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-hauts-de-france.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-ile-de-france.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-normandie.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-nouvelle-aquitaine.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-occitanie.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-pays-de-la-loire.htm",
        "https://www.fnaim.fr/agences-immobilieres/43-provence-alpes-cote-d-azur.htm",
    ]

    def parse(self, response: Response) -> Iterable:
        # Each region page embeds only the first 50 agencies; the listing
        # endpoint accepts a larger page size to return the whole region.
        href = response.xpath("//a[contains(@href, '/43-agences.htm')]/@href").get()
        href = re.sub(r"mp=\d+", "mp=2000", href)
        href = re.sub(r"ip=\d+", "ip=1", href)
        yield response.follow(href, callback=self.parse_listing)

    def parse_listing(self, response: Response) -> Iterable[Feature]:
        for ld in LinkedDataParser.iter_linked_data(response):
            if ld.get("@type") != "ItemList":
                continue
            for entry in ld["itemListElement"]:
                item = LinkedDataParser.parse_ld(entry["item"])
                item["ref"] = re.search(r"fnaim\.fr/[a-z-]+/(\d+)/", entry["item"]["url"]).group(1)
                # Some records publish latitude/longitude swapped; France (incl. overseas) never has latitude outside this range.
                if item["lat"] is not None and (item["lat"] < -22 or item["lat"] > 51.5) and -22 <= item["lon"] <= 51.5:
                    item["lat"], item["lon"] = item["lon"], item["lat"]
                apply_category(Categories.OFFICE_ESTATE_AGENT, item)
                yield item
