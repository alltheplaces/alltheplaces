import json
import re
from typing import Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class LaMaisonBleueFRSpider(Spider):
    name = "la_maison_bleue_fr"
    start_urls = ["https://www.la-maison-bleue.fr/sitemap.xml"]
    # Softr (Airtable-backed) record endpoint behind each /creche/ detail page; the
    # record's "SEO:JSON-LD" field carries a schema.org ChildCare object with all fields.
    record_url = (
        "https://www.la-maison-bleue.fr/v1/datasource/airtable/"
        "51cf99d0-21bd-4674-aceb-5bc5c3283fab/7197cc98-ab7a-46b6-907d-f12d1e20cf33/"
        "81d2f92b-d5a5-4ec4-ad84-e15bc260ea97/8451e580-9a9d-4080-ace0-2b6262a738a6/data/{}"
    )
    record_body = json.dumps(
        {"options": {"cellFormat": "json", "timeZone": "Europe/Paris", "userLocale": "en-US"}, "filterCriteria": {}}
    )
    type_fr = {"Crèche multi-accueil": "multiaccueil", "Micro-crèche": "microcrèche"}
    # Partner networks with a verified Wikidata entity (the others have none)
    brand_wikidata = {"Les Bambins D’Abord": "Q130214605", "Lpcr Reseau (Les Petits Chaperons Rouges)": "Q130214582"}

    def parse(self, response: Response) -> Iterable[Request]:
        for url in response.xpath("//*[local-name()='sitemap']/*[local-name()='loc']/text()").getall():
            yield Request(url, callback=self.parse_sitemap)

    def parse_sitemap(self, response: Response) -> Iterable[Request]:
        for url in response.xpath("//*[local-name()='url']/*[local-name()='loc']/text()").getall():
            if "/creche/" in url and "/r/rec" in url:
                yield Request(
                    self.record_url.format(url.rsplit("/r/", 1)[-1]),
                    method="POST",
                    headers={"Content-Type": "application/json"},
                    body=self.record_body,
                    callback=self.parse_record,
                )

    def parse_record(self, response: Response) -> Iterable[Feature]:
        fields = response.json()["records"][0]["fields"]
        fiche = json.loads(fields.get("Fiche – l'essentiel (JSON)") or "{}")
        ld = json.loads(fields["SEO:JSON-LD"])
        item = LinkedDataParser.parse_ld(ld)
        item["ref"] = response.url.rsplit("/data/", 1)[-1]
        item.pop("phone")  # national hotline, not branch-specific
        months, years = re.match(r"(\d+) mois à (\d+) ans", ld["additionalProperty"][0]["value"]).groups()
        item["extras"].update(
            {
                "capacity": str(fiche["places"]),
                "kindergarten:FR": self.type_fr[fiche["type"]],
                "isced:level": "0",
                "fee": "yes",
                "min_age": f"{months} month" + ("s" if int(months) > 1 else ""),
                "max_age": years,
            }
        )
        if fiche.get("partenaire"):
            item["brand"] = fiche["gestionnaire"]
            if qid := self.brand_wikidata.get(fiche["gestionnaire"]):
                item["brand_wikidata"] = qid
        else:
            item["branch"] = item.pop("name")
            item["name"] = "La Maison Bleue"
            item["operator"] = "La Maison Bleue"
            item["operator_wikidata"] = "Q130395682"
        if "Parking" in fields:
            apply_yes_no(Extras.PARKING, item, fields["Parking"] == "true")
        apply_category(Categories.KINDERGARTEN, item)
        yield item
