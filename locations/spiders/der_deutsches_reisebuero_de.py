from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.linked_data_parser import LinkedDataParser


class DerDeutschesReisebueroDESpider(Spider):
    name = "der_deutsches_reisebuero_de"
    item_attributes = {"name": "Dertour Reisebüro", "brand": "Dertour Reisebüro", "brand_wikidata": "Q56729186"}
    allowed_domains = ["www.dertour-reisebuero.de"]
    # robots.txt disallows /wp-admin/ (except admin-ajax.php) and
    # /*blackhole, neither of which affects the wp-json listing below.

    # This site is shared by two distinct franchise networks under the same
    # WordPress "Reisebüros" post type: "DERTOUR Reisebüro" (this brand,
    # Q56729186) and "DERPART Reisebüro" (a separate cooperative brand,
    # Q1200317). Only pages headlined "DERTOUR Reisebüro" are kept.
    brand_prefix = "DERTOUR Reisebüro"

    def make_listing_request(self, page: int) -> JsonRequest:
        return JsonRequest(
            url=f"https://www.dertour-reisebuero.de/wp-json/wp/v2/reisebuero?per_page=100&page={page}&_fields=id,link",
            meta={"page": page},
        )

    async def start(self) -> AsyncIterator[Request]:
        yield self.make_listing_request(1)

    def parse(self, response: Response, **kwargs: Any) -> Any:
        agencies = response.json()

        for agency in agencies:
            yield Request(agency["link"], callback=self.parse_agency, meta={"ref": agency["id"]})

        if len(agencies) == 100:
            yield self.make_listing_request(response.meta["page"] + 1)

    def parse_agency(self, response: Response) -> Any:
        item = LinkedDataParser.parse(response, "TravelAgency")
        if not item["name"].startswith(self.brand_prefix):
            # Skip DERPART Reisebüro (and any other) locations sharing this site.
            return

        item["ref"] = response.meta["ref"]
        item["branch"] = item.pop("name").removeprefix(self.brand_prefix).strip()

        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)

        yield item
