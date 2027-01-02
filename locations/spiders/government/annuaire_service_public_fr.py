import io
import re
import tarfile
from collections import Counter
from typing import Any, AsyncIterator, Iterable
from urllib.parse import urlparse

import ijson
from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, day_range, sanitise_day
from locations.items import Feature
from locations.licenses import Licenses
from locations.pipelines.address_clean_up import merge_address_lines

# https://www.data.gouv.fr/datasets/service-public-gouv-fr-annuaire-de-ladministration-base-de-donnees-locales
DATASET_URL = "https://www.data.gouv.fr/api/1/datasets/r/73302880-e4df-4d4c-8676-1a61bb997f3d"

# Tagging follows https://wiki.openstreetmap.org/wiki/France/Services_Publics
# and https://wiki.openstreetmap.org/wiki/France/Gendarmerie_nationale
BRANCH_RE = re.compile(r"^.+?\s+-\s+(?P<branch>.+)$")

GENDARMERIE = {
    "item_attributes": {"operator": "Gendarmerie nationale", "operator_wikidata": "Q1422336"},
    "extras": {"police:FR": "gendarmerie"},
    "name": "Gendarmerie nationale",
    "official_name": True,
}

GOV_TAX = {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "tax"}}
CHAMBER = {"category": Categories.OFFICE_GOVERNMENT}
COURTHOUSE = {"category": Categories.COURTHOUSE}

TYPES = {
    "ccas": {
        "nom_re": BRANCH_RE,
        "item_attributes": {"brand": "Centre Communal d'Action Sociale", "brand_wikidata": "Q2944984"},
        "category": {"amenity": "social_facility", "social_facility": "outreach"},
        "extras": {"short_name": "CCAS", "social_facility:for": "community"},
    },
    "france_services": {
        "item_attributes": {"brand": "France Services", "brand_wikidata": "Q24931343"},
        "category": {"office": "government"},
        "extras": {"government": "public_service"},
        "name": "France Services",
        "nom_re": re.compile(r"^France services\b.*?\s+-\s+(?P<branch>.+)$", re.IGNORECASE),
        # The national portal is listed first on almost every record.
        "drop_website_hosts": {"www.france-services.gouv.fr"},
    },
    "pmi": {
        "nom_re": BRANCH_RE,
        "name": "Centre de protection maternelle et infantile",
        "category": {"amenity": "social_facility", "social_facility": "ambulatory_care"},
        "extras": {"short_name": "PMI", "social_facility:for": "child"},
    },
    "mission_locale": {
        "nom_re": BRANCH_RE,
        "name": "Mission locale",
        "category": {"amenity": "social_facility", "social_facility": "outreach"},
        "extras": {"short_name": "Milo", "social_facility:for": "juvenile"},
    },
    "france_travail": {
        "item_attributes": {"brand": "France Travail", "brand_wikidata": "Q8901192"},
        "category": Categories.OFFICE_EMPLOYMENT_AGENCY,
        "nom_re": re.compile(r"^(?:Agence|Relai)\b.*?France Travail\s*(?P<branch>.+)$"),
        # The only telephone and website given are the national ones.
        "contact": False,
    },
    "gendarmerie": {**GENDARMERIE, "category": Categories.POLICE},
    "gendarmerie_moto": {**GENDARMERIE, "category": Categories.POLICE},
    "gendarmerie_montagne": {
        **GENDARMERIE,
        "category": {"emergency": "mountain_rescue"},
        "nom_re": BRANCH_RE,
    },
    "cirgn": {
        **GENDARMERIE,
        "category": {"office": "police"},
        "extras": {"police:FR": "gendarmerie", "military": "office"},
    },
    "mairie": {"category": {"amenity": "townhall"}},
    "epci": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "local_authority"}},
    "cg": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "parliament", "admin_level": "6"}},
    "cr": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "parliament", "admin_level": "4"}},
    "prefecture": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "prefecture"}},
    "sous_pref": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "prefecture"}},
    "caf": {
        "category": Categories.OFFICE_GOVERNMENT,
        "extras": {"government": "social_welfare"},
        "item_attributes": {"operator": "Caisse d'Allocations Familiales", "operator_wikidata": "Q1395254"},
    },
    "cpam": {
        "category": Categories.OFFICE_GOVERNMENT,
        "extras": {"government": "social_security"},
        "item_attributes": {"operator": "Caisse Primaire d'Assurance Maladie", "operator_wikidata": "Q2110238"},
    },
    "urssaf": {
        "category": Categories.OFFICE_GOVERNMENT,
        "extras": {"government": "tax"},
        "item_attributes": {"operator": "URSSAF", "operator_wikidata": "Q3550086"},
    },
    "sip": GOV_TAX,
    "sie": GOV_TAX,
    "centre_impots_fonciers": GOV_TAX,
    "cci": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "chamber_of_commerce"}},
    "chambre_metier": CHAMBER,
    "chambre_metier_reg": CHAMBER,
    "chambre_agriculture": CHAMBER,
    "cio": {"category": {"office": "educational_institution"}, "extras": {"education": "guidance_counselling"}},
    "crc": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "audit"}},
    "ta": COURTHOUSE,
    "caa": COURTHOUSE,
    "sdis": {"category": Categories.OFFICE_GOVERNMENT},
    "rectorat": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "education"}},
    "inspection_academique": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "education"}},
}

# Bounding boxes (west, south, east, north) of metropolitan France and overseas territories.
FR_BOXES = [
    (-7.5, 41.0, 10.5, 52.0),  # métropole + Corse
    (-63.2, 14.3, -60.5, 18.3),  # Antilles (Martinique, Guadeloupe, Saint-Martin, Saint-Barthélemy)
    (-54.7, 2.0, -51.5, 6.0),  # Guyane
    (55.1, -21.9, 56.3, -20.5),  # La Réunion
    (44.9, -13.2, 45.4, -12.5),  # Mayotte
    (-56.6, 46.6, -56.0, 47.3),  # Saint-Pierre-et-Miquelon
    (-178.3, -14.4, -176.0, -13.0),  # Wallis-et-Futuna
    (-155.0, -28.0, -134.0, -8.0),  # Polynésie française
    (163.0, -23.0, 168.0, -19.5),  # Nouvelle-Calédonie
    (45.0, -50.0, 78.0, -37.0),  # TAAF
]


class AnnuaireServicePublicFRSpider(Spider):
    name = "annuaire_service_public_fr"
    allowed_domains = ["data.gouv.fr", "service-public.gouv.fr"]
    # robots.txt blocks the /api/1/datasets/r/ path
    custom_settings = {"ROBOTSTXT_OBEY": False}
    dataset_attributes = Licenses.ETALAB2.value | {
        "source": "dataset",
        "attribution:name": "Direction de l'information légale et administrative (DILA)",
        "attribution:website": "https://lannuaire.service-public.gouv.fr/",
    }

    async def start(self) -> AsyncIterator[Request]:
        # The archive is ~350 MB, slower than the default 180 s download timeout.
        yield Request(url=DATASET_URL, meta={"download_timeout": 900})

    def parse(self, response: Response) -> Iterable[Any]:
        contacts: Counter = Counter()
        items = []
        with tarfile.open(fileobj=io.BytesIO(response.body), mode="r|bz2") as tar:
            # All types, including mairie, come from this file. The archive's other
            # member is a zip mapping each commune to organisation ids.
            member = next(m for m in tar if m.name.endswith("-data.gouv_local.json"))
            for location in ijson.items(tar.extractfile(member), "service.item"):
                contacts.update(t["valeur"] for t in location["telephone"])
                contacts.update(location["adresse_courriel"])
                contacts.update(w["valeur"] for w in location["site_internet"])
                contacts.update(location["telecopie"])
                for pivot in location["pivot"]:
                    if config := TYPES.get(pivot["type_service_local"]):
                        if item := self.parse_location(location, config):
                            items.append(item)
                        break

        for item in items:
            # A contact shared by more than 20 records is a national hotline or portal.
            for container, field in (
                (item, "phone"),
                (item, "email"),
                (item, "website"),
                (item["extras"], "contact:fax"),
            ):
                if value := container.get(field):
                    container[field] = "; ".join(v for v in value.split("; ") if contacts[v] <= 20)
            yield item

    def parse_location(self, location: dict, config: dict) -> Feature | None:
        # "Adresse postale" entries are mailing addresses, not the premises.
        address = next((a for a in location["adresse"] if a["type_adresse"] == "Adresse"), None)
        if not address:
            return None

        item = Feature()
        item["ref"] = location["id"]
        item.update(config.get("item_attributes", {}))
        if (nom_re := config.get("nom_re")) and (match := nom_re.match(location["nom"])):
            item["branch"] = match["branch"]
        if name := config.get("name"):
            item["name"] = name
        elif "branch" not in item:
            item["name"] = location["nom"]
        if config.get("official_name"):
            item["extras"]["official_name"] = location["nom"]
        item["street_address"] = merge_address_lines(
            [address["complement1"], address["complement2"], address["numero_voie"]]
        )
        item["postcode"] = address["code_postal"]
        item["city"] = address["nom_commune"]
        if address["latitude"]:
            lat, lon = float(address["latitude"]), float(address["longitude"])
            # Some source coordinates are swapped or sign-flipped.
            for la, lo in ((lat, lon), (lon, lat), (lat, -lon)):
                if any(w <= lo <= e and s <= la <= n for w, s, e, n in FR_BOXES):
                    item["lat"], item["lon"] = la, lo
                    break
        item["extras"]["ref:FR:SIRET"] = location["siret"]
        apply_category(config["category"], item)
        for key, value in config.get("extras", {}).items():
            item["extras"][key] = value

        if config.get("contact", True):
            self.set_contact(item, location, config)

        oh = OpeningHours()
        for rule in location["plage_ouverture"]:
            # A handful of records leave the end of the range empty.
            if start := sanitise_day(rule["nom_jour_debut"], DAYS_FR):
                days = day_range(start, sanitise_day(rule["nom_jour_fin"], DAYS_FR) or start)
                for slot in ("1", "2"):
                    oh.add_days_range(
                        days, rule[f"valeur_heure_debut_{slot}"], rule[f"valeur_heure_fin_{slot}"], "%H:%M:%S"
                    )
        item["opening_hours"] = oh
        return item

    def set_contact(self, item: Feature, location: dict, config: dict) -> None:
        item["phone"] = "; ".join(t["valeur"] for t in location["telephone"])
        item["extras"]["contact:fax"] = "; ".join(location["telecopie"])
        if location["adresse_courriel"]:
            item["email"] = location["adresse_courriel"][0]
        # website must be a single URL: prefer a non-dropped host, else the first one.
        websites = [w["valeur"] for w in location["site_internet"] if w["valeur"]]
        dropped = config.get("drop_website_hosts", ())
        if websites := [w for w in websites if urlparse(w).hostname not in dropped] or websites:
            item["website"] = websites[0]
        for social in location["reseau_social"]:
            url = social["valeur"]
            host = urlparse(url).hostname or ""
            platform = host.split(".")[-2] if "." in host else host
            # Drop tracking query strings, except where the query is the id.
            if platform in ("facebook", "instagram") and "profile.php" not in url:
                url = url.split("?", 1)[0]
            if platform == "facebook":
                item["facebook"] = url
            elif platform in ("twitter", "x"):
                item["twitter"] = url
            elif platform in ("instagram", "linkedin", "youtube", "tiktok", "mastodon"):
                item["extras"][f"contact:{platform}"] = url
