from collections.abc import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class CimmImmobilierFRLUSpider(JSONBlobSpider):
    name = "cimm_immobilier_fr_lu"
    item_attributes = {"brand": "Cimm Immobilier", "name": "Cimm Immobilier"}
    locations_key = "data"
    name_is_branch = True
    start_urls = ["https://cimm.com/agences?page=1"]

    async def start(self):
        for url in self.start_urls:
            yield Request(url, headers={"X-Requested-With": "XMLHttpRequest"})

    def pre_process_data(self, feature: dict) -> None:
        feature.pop("state")
        feature["phone"] = feature["primary_phone"]
        feature["email"] = feature["primary_email"]
        feature["postcode"] = feature["postal_code"]
        feature["address1"] = feature["street_address"]

    def parse(self, response: Response) -> Iterable[Feature | Request]:
        yield from super().parse(response)
        next_page = response.json()["metadata"]["next_page"]
        if next_page:
            yield Request(
                f"https://cimm.com/agences?page={next_page}",
                headers={"X-Requested-With": "XMLHttpRequest"},
            )

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        apply_category(Categories.OFFICE_ESTATE_AGENT, item)
        website = feature["main_website"]
        if website:
            item["website"] = website["external_url"] if website["is_external"] else website["base_url"]
        siret = feature["company_siret"]
        if siret:
            item["extras"]["ref:FR:SIRET" if len(siret) == 14 else "ref:FR:SIREN"] = siret
        if feature["opening_hours"]:
            oh = OpeningHours()
            for hours in feature["opening_hours"]:
                oh.add_range(DAYS[hours["day"] - 1], hours["from"][:5], hours["to"][:5])
            item["opening_hours"] = oh
        yield item
