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
    start_urls = ["https://www.fnaim.fr/4366-agences-immobilieres.htm"]
    # Bounding boxes of France incl. overseas territories: (min_lat, max_lat, min_lon, max_lon)
    FRANCE_BBOXES = (
        (41.0, 51.5, -5.5, 9.9),  # metropolitan France incl. Corsica
        (14.0, 18.3, -63.4, -60.7),  # Antilles, Saint-Barth, Saint-Martin
        (2.0, 6.0, -54.7, -51.5),  # French Guiana
        (-21.5, -20.7, 55.1, 56.0),  # Reunion
        (-13.1, -12.5, 44.9, 45.4),  # Mayotte
        (46.7, 47.2, -56.5, -56.1),  # Saint-Pierre-et-Miquelon
        (-22.6, -19.9, 163.5, 167.2),  # New Caledonia
        (-28.0, -7.0, -160.0, -134.0),  # French Polynesia
        (-13.5, -13.1, -176.4, -176.0),  # Wallis-et-Futuna
    )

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
        for ld in LinkedDataParser.iter_linked_data(response):
            if ld.get("@type") != "ItemList":
                continue
            for entry in ld["itemListElement"]:
                item = LinkedDataParser.parse_ld(entry["item"])
                item["ref"] = re.search(r"fnaim\.fr/[a-z-]+/(\d+)/", entry["item"]["url"]).group(1)
                # Some records publish latitude/longitude swapped; France (incl. overseas) never has latitude outside this range.
                if (
                    item["lat"] is not None
                    and item["lon"] is not None
                    and (item["lat"] < -22 or item["lat"] > 51.5)
                    and -22 <= item["lon"] <= 51.5
                ):
                    item["lat"], item["lon"] = item["lon"], item["lat"]
                # A few records carry corrupt coordinates abroad; the agency address is French, so only the pin is dropped.
                if item["lat"] is not None and not any(
                    min_lat <= item["lat"] <= max_lat and min_lon <= item["lon"] <= max_lon
                    for min_lat, max_lat, min_lon, max_lon in self.FRANCE_BBOXES
                ):
                    item["lat"] = item["lon"] = None
                apply_category(Categories.OFFICE_ESTATE_AGENT, item)
                yield item
