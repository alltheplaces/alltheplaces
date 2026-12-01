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
from locations.hours import DAYS, DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.licenses import Licenses
from locations.pipelines.address_clean_up import merge_address_lines

# https://www.data.gouv.fr/datasets/service-public-gouv-fr-annuaire-de-ladministration-base-de-donnees-locales
# The dataset's file is a few-hundred-MB tar.bz2 of the whole annuaire;
# the spider handles only one of both files it contains for now.
DATASET_URL = "https://www.data.gouv.fr/api/1/datasets/r/73302880-e4df-4d4c-8676-1a61bb997f3d"

# OSM tags per pivot type_service_local, with the reference for each choice:
# - CCAS: https://forum.openstreetmap.fr/t/comment-cartographier-un-ccas-centre-communal-daction-sociale/6487
# - France Services: NSI id franceservices-f941ae
# - PMI: https://wiki.openstreetmap.org/wiki/FR:Comment_cartographier_un_(sant%C3%A9)#:~:text=PMI
# - Mission locale: https://wiki.openstreetmap.org/wiki/France/Services_Publics#Mission_locale
# - Gendarmerie nationale (brigades, PGHM, CIR):
#   https://wiki.openstreetmap.org/wiki/France/Gendarmerie_nationale
# - Sections with an exact dataset counterpart:
#   https://wiki.openstreetmap.org/wiki/France/Services_Publics
# - Fire service HQ (SDIS état-major): office=government per
#   https://wiki.openstreetmap.org/wiki/FR:Tag:amenity%3Dfire_station
# - Education administrations (rectorat, DSDEN): office=government +
#   government=education per
#   https://wiki.openstreetmap.org/wiki/Administrations_de_l%27%C3%89ducation
# Types whose name is "<brand> - <locality>" share BRAND_RE: the prefix is
# the brand, the suffix after " - " the branch, and no name is set.
BRANCH_RE = re.compile(r"^.+?\s+-\s+(?P<branch>.+)$")
BRAND_BRANCH = {"name": None, "nom_re": BRANCH_RE}

# Every structure on the gendarmerie wiki page is operated by the Gendarmerie
# nationale; name and official_name follow the page's tagging.
GENDARMERIE = {
    "item_attributes": {"operator": "Gendarmerie nationale", "operator_wikidata": "Q1422336"},
    "extras": {"police:FR": "gendarmerie"},
    "name": "Gendarmerie nationale",
    "official_name": True,
}

GOV_TAX = {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "tax"}}
CHAMBER_OF_COMMERCE = {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "chamber_of_commerce"}}
COURTHOUSE = {"category": Categories.COURTHOUSE}

TYPES = {
    "ccas": {
        **BRAND_BRANCH,
        "item_attributes": {"brand": "Centre communal d'action sociale", "brand_wikidata": "Q2944984"},
        "category": {"amenity": "social_facility", "social_facility": "outreach"},
        "extras": {"short_name": "CCAS", "social_facility:for": "community"},
    },
    "france_services": {
        "item_attributes": {"brand": "France Services", "brand_wikidata": "Q24931343"},
        "category": {"office": "government"},
        "extras": {"government": "public_service"},
        "name": "France Services",
        "nom_re": re.compile(r"^France services\b.*?\s+-\s+(?P<branch>.+)$", re.IGNORECASE),
        # The national portal is listed first on almost every record; prefer a
        # local page when there is one.
        "drop_website_hosts": {"www.france-services.gouv.fr"},
    },
    "pmi": {
        **BRAND_BRANCH,
        "item_attributes": {"brand": "Centre de protection maternelle et infantile"},
        "category": {"amenity": "social_facility", "social_facility": "ambulatory_care"},
        "extras": {"short_name": "PMI", "social_facility:for": "child"},
    },
    "mission_locale": {
        **BRAND_BRANCH,
        "item_attributes": {"brand": "Mission locale", "brand_wikidata": "Q3316889"},
        "category": {"amenity": "social_facility", "social_facility": "outreach", "office": "government"},
        "extras": {"short_name": "Milo", "social_facility:for": "juvenile", "government": "employment_agency"},
    },
    "france_travail": {
        "item_attributes": {"brand": "France Travail", "brand_wikidata": "Q8901192"},
        "category": Categories.OFFICE_EMPLOYMENT_AGENCY,
        "name": None,
        "nom_re": re.compile(r"^(?:Agence|Relai)\b.*?France Travail\s*(?P<branch>.+)$"),
        # The only telephone and website given are the national hotline (3949)
        # and francetravail.fr, shared by every office.
        "contact": False,
    },
    # Brigades welcoming the public, incl. motorised ones (pelotons motorisés).
    "gendarmerie": {**GENDARMERIE, "category": Categories.POLICE},
    "gendarmerie_moto": {**GENDARMERIE, "category": Categories.POLICE},
    # Pelotons de gendarmerie de haute montagne.
    "gendarmerie_montagne": {
        **GENDARMERIE,
        "category": {"emergency": "mountain_rescue"},
        "nom_re": re.compile(r"^Peloton de gendarmerie de haute montagne \(PGHM\) - (?P<branch>.+)$"),
        "official_name": "Peloton de gendarmerie de haute montagne de {branch}",
        "short_name": "PGHM de {branch}",
    },
    # Centres d'information et de recrutement (CIR/CRCS).
    "cirgn": {
        **GENDARMERIE,
        "category": {"office": "police"},
        "extras": {"police:FR": "gendarmerie", "military": "office"},
    },
    # Sections of https://wiki.openstreetmap.org/wiki/France/Services_Publics
    # with an exact counterpart in the dataset.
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
    "cci": CHAMBER_OF_COMMERCE,
    "chambre_metier": CHAMBER_OF_COMMERCE,
    "chambre_metier_reg": CHAMBER_OF_COMMERCE,
    "chambre_agriculture": CHAMBER_OF_COMMERCE,
    "cio": {"category": {"office": "educational_institution"}, "extras": {"education": "guidance_counselling"}},
    "mjd": {
        "category": Categories.OFFICE_GOVERNMENT,
        "extras": {"government": "legal_outreach", "short_name": "MJD"},
    },
    "crc": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "audit"}},
    "ta": COURTHOUSE,
    "caa": COURTHOUSE,
    "tgi": COURTHOUSE,
    "ti": COURTHOUSE,
    "te": COURTHOUSE,
    "tribunal_commerce": COURTHOUSE,
    "cour_appel": COURTHOUSE,
    # SDIS état-major: office=government (not amenity=fire_station) per the
    # FR:Tag:amenity=fire_station page. operator=SDIS XX / operator:wikidata are
    # TODO below (per-department values not all known).
    "sdis": {"category": Categories.OFFICE_GOVERNMENT},
    # Education administrations per Administrations_de_l'Éducation.
    "rectorat": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "education"}},
    "inspection_academique": {"category": Categories.OFFICE_GOVERNMENT, "extras": {"government": "education"}},
}

SOCIAL_PLATFORMS = {"facebook", "twitter", "x", "instagram", "linkedin", "youtube", "tiktok", "mastodon"}
SOCIAL_FIELDS = {"facebook": "facebook", "twitter": "twitter", "x": "twitter"}

# Generous bounding boxes (west, south, east, north) of metropolitan France
# and each overseas territory.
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


def clean_url(url: str) -> str:
    # The website validator rejects Punycode hosts; use the unicode form.
    host = urlparse(url).hostname or ""
    if any(part.startswith("xn--") for part in host.split(".")):
        return url.replace(host, host.encode("ascii").decode("idna"))
    return url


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
        counts: Counter = Counter()
        items = []
        with tarfile.open(fileobj=io.BytesIO(response.body), mode="r|bz2") as tar:
            member = next(m for m in tar if m.name.endswith(".json"))
            for location in ijson.items(tar.extractfile(member), "service.item"):
                self.count_contacts(location, counts)
                for pivot in location["pivot"]:
                    if config := TYPES.get(pivot["type_service_local"]):
                        if item := self.parse_location(location, config):
                            items.append(item)
                        break
        for item in items:
            self.drop_shared_contacts(item, counts)
            yield item

    def french_coords(self, lat: float, lon: float) -> tuple[float, float] | None:
        # Keep only points in France (incl. overseas). Some records carry
        # swapped or sign-flipped coordinates: fix them when the corrected
        # point is in France, drop the record otherwise.
        for la, lo in ((lat, lon), (lon, lat), (lat, -lon)):
            if any(w <= lo <= e and s <= la <= n for w, s, e, n in FR_BOXES):
                return la, lo
        return None

    def count_contacts(self, location: dict, counts: Counter) -> None:
        for t in location["telephone"]:
            if t["valeur"]:
                counts[("phone", t["valeur"])] += 1
        for email in location["adresse_courriel"]:
            if email:
                counts[("email", email)] += 1
        for w in location["site_internet"]:
            if w["valeur"]:
                counts[("website", clean_url(w["valeur"]))] += 1
        for fax in location["telecopie"]:
            if fax:
                counts[("fax", fax)] += 1

    def drop_shared_contacts(self, item: Feature, counts: Counter) -> None:
        # A contact value present on more than 20 records of the dataset is a
        # national hotline or portal, not specific to this location: drop it.
        fields = (
            (item, "phone", "phone"),
            (item, "email", "email"),
            (item, "website", "website"),
            (item["extras"], "contact:fax", "fax"),
        )
        for container, field, key in fields:
            if value := container.get(field):
                kept = [v for v in value.split(";") if counts[(key, v)] <= 20]
                if kept:
                    container[field] = ";".join(kept)
                else:
                    del container[field]

    def parse_location(self, location: dict, config: dict) -> Feature | None:
        # "Adresse postale" entries are PO boxes and carry no coordinates.
        addresses = [a for a in location["adresse"] if a["type_adresse"] == "Adresse"]
        if not addresses or not addresses[0].get("latitude"):
            return None
        address = addresses[0]
        coords = self.french_coords(float(address["latitude"]), float(address["longitude"]))
        if not coords:
            return None

        item = Feature()
        item["ref"] = location["id"]
        item.update(config.get("item_attributes", {}))
        self.set_name_branch(item, location, config)
        item["street_address"] = merge_address_lines(
            [address["complement1"], address["complement2"], address["numero_voie"]]
        )
        item["postcode"] = address["code_postal"]
        item["city"] = address["nom_commune"]
        item["lat"], item["lon"] = coords
        if location["siret"]:
            item["extras"]["ref:FR:SIRET"] = location["siret"]
        apply_category(config["category"], item)
        for key, value in config.get("extras", {}).items():
            item.set_tag(key, value)
        self.strip_short_name(item, config)
        if config.get("contact", True):
            self.set_contact(item, location, config)
        item["opening_hours"] = self.parse_opening_hours(location["plage_ouverture"] or [])
        return item

    def set_name_branch(self, item: Feature, location: dict, config: dict) -> None:
        nom = location["nom"]
        groups = {}
        if (nom_re := config.get("nom_re")) and (match := nom_re.match(nom)):
            groups = match.groupdict()
            item["branch"] = groups["branch"]
            if config.get("name") is None:
                return
        if (name := config.get("name")) is not None:
            item["name"] = name
        elif "branch" not in item:
            item["name"] = nom
        if (official_name := config.get("official_name")) is not None:
            item.set_tag(
                "official_name", nom if official_name is True or not groups else official_name.format(**groups)
            )
        if (short_name := config.get("short_name")) and groups:
            item.set_tag("short_name", short_name.format(**groups))

    def strip_short_name(self, item: Feature, config: dict) -> None:
        # The short_name already carries the acronym: never leave it in
        # parentheses in a text field (URLs keep their slug untouched).
        short_name = item.get_tag("short_name") or config.get("extras", {}).get("short_name")
        if short_name:
            paren = re.compile(rf"\s*\({re.escape(short_name)}\)", re.IGNORECASE)
            for field in ("name", "branch", "street_address", "city"):
                if item.get(field):
                    item[field] = paren.sub("", item[field])

    def set_contact(self, item: Feature, location: dict, config: dict) -> None:
        phones = [t["valeur"] for t in location["telephone"] if t["valeur"]]
        if phones:
            item["phone"] = ";".join(phones)
        if location["adresse_courriel"]:
            item["email"] = location["adresse_courriel"][0]
        websites = [clean_url(w["valeur"]) for w in location["site_internet"] if w["valeur"]]
        dropped = config.get("drop_website_hosts", ())
        # website must be a single URL: prefer a non-dropped host, else the first one.
        websites = [w for w in websites if urlparse(w).hostname not in dropped] or websites
        if websites:
            item["website"] = websites[0]
        if location["telecopie"]:
            item["extras"]["contact:fax"] = ";".join(location["telecopie"])
        for social in location["reseau_social"]:
            host = urlparse(social["valeur"]).hostname or ""
            platform = host.split(".")[-2] if "." in host else host
            value = social["valeur"]
            if platform in ("facebook", "instagram") and "profile.php" not in value:
                # Drop tracking query strings (?locale=..., ?__tn__=...), but
                # keep profile.php?id=... where the query is the identifier.
                value = value.split("?", 1)[0]
            if field := SOCIAL_FIELDS.get(platform):
                item[field] = value
            elif platform in SOCIAL_PLATFORMS:
                item["extras"][f"contact:{platform}"] = value

    def parse_opening_hours(self, ranges: list[dict]) -> OpeningHours:
        oh = OpeningHours()
        for day_range in ranges:
            start = sanitise_day(day_range["nom_jour_debut"], DAYS_FR)
            # A handful of records leave the end of the range empty.
            end = sanitise_day(day_range["nom_jour_fin"], DAYS_FR) or start
            if not start:
                continue
            first, last = DAYS.index(start), DAYS.index(end)
            days = DAYS[first : last + 1] if first <= last else DAYS[first:] + DAYS[: last + 1]
            for slot in ("1", "2"):
                oh.add_days_range(
                    days,
                    day_range[f"valeur_heure_debut_{slot}"],
                    day_range[f"valeur_heure_fin_{slot}"],
                    time_format="%H:%M:%S",
                )
        return oh


# TODO - other dataset types :
#   Priority: point_justice (2524), cij (1442)
#   Security (police, gendarmerie HQs, fire brigades): police_municipale (3607), commissariat_police
#     (719), bureau_de_douane (169), ddpn_dipn (103), ber (98), gendarmerie_departementale (97),
#     dmd (90), drddi (53), dir_pj (18), crfpn (15), sgami (10), dz_paf (8), dzpn (6), emzpn (2), paris_ppp (2),
#     sz_pj (1), pp_marseille (1), sz_rt (1), paris_ppp_gesvres (1)
# TODO - France/Sécurité_civile and France/Protection_Civile wiki pages describe structures with no
#   counterpart in the annuaire (zones de défense, bases hélicoptères, UIISC/ESOL, pélicandromes, AASC,
#   FNPC/ADPC, centres de formation PC): nothing to import from this dataset.
# TODO - pompiers (FR:Tag:amenity=fire_station): CIS/centres de secours are not in the annuaire (only SDIS
#   états-majors, tagged office=government). operator=SDIS XX (department number) and operator:wikidata per
#   SDIS not set: only known QIDs are Rhône Q61455835, Corse-du-Sud Q88767670, Haute-Corse Q88767749.
#   government=fire_service subtag is still pending community approval - not applied.
# TODO - éducation (Administrations_de_l'Éducation): ref:UAI comes from data.education.gouv.fr, not the
#   annuaire; DSDEN short_name=DSDEN XX / old_name / alt_name need the department number; IEN circonscriptions,
#   Canopé, INSPÉ, ENSFEA have no annuaire type or no tags on the wiki page.
# TODO - gendarmerie fields only in the separate opendata file "Liste des unités de gendarmerie accueillant
#   du public" (data.gouv.fr), not in the annuaire: ref:FR:GendarmerieNationale, seasonal=yes (postes
#   provisoires), emergency_phone= (PGHM). CIR opening_hours_1 (natural language) not available either.
#   addr:full (PGHM/CIR on the wiki page) is covered by the structured address fields instead.
#   Justice: prudhommes (216), bav (169), vif_tj (162), ordre_avocats (162), cdad (105), codefi (103), ccsf (103),
#     conciliateur_fiscal (100), commission_conciliation (100), maison_arret (73), centre_penitentiaire (67),
#     ddpjj (55), spip (43), aav (43), vif_ca (37), huissiers_justice (33), centre_detention (28), tae (12),
#     drsp (10), drpjj (9), csl (9), esm (6), maison_centrale (5)
#   Public finance and taxes: tresorerie (795), bdf (185), hypotheque (126), dd_fip (105),
#     paierie_departementale (73), credit_municipal (42), prs (20), sde (19), dr_fip (18), paierie_regionale (14),
#     dcf (9)
#   Social and medico-social services: clic (780), mds (531), fr_renov (464), pcb (458), pif (353),
#     point_accueil_numerique (274), prefecture_greffe_associations (198), anah (148), accompagnement_personnes_agees
#     (142), crib (135), cicas (115), cidf (114), ddva (106), maison_handicapees (103), adil (101), dd_femmes (97),
#     maia (86), maison_emploi (67), agefiph (20), drva (17), dr_femmes (17)
#   Social security and health: ssti (263), msa (177), samu (99), ars_antenne (96), laboratoire_departemental (82),
#     chu (35), crpv (30), ars (20), carsat (20), rrc (16)
#   Employment and training: afpa (185), greta (163), droit_travail (111), suio (100), cap_emploi (96),
#     apec (81), ddets (57), ddcspp (46), dronisep (27), aract (25), epide (19), arlci (18), direccte (18),
#     mediateur_france_travail (18), apecita (16), dr_france_travail (11)
#   Education and research: canope_atelier (102), sdjes (97), crous (62), bsn (34), espe (31), drajes (20),
#     drari (19), cnrs (17), creps (17), inpi (13), canope_dt (12)
#   Local authorities: mda (387), md (173), mr (63), parc_naturel_regional (58)
#   Environment, planning, transport: safer (99), ddt (93), caue (93), dreal_ut (90), ddpp (51), draf (30), ademe
#     (30), drac (29), dreal (26), dml (21), onf (18), ofb (12), dir_meteo (12), did_routes (11), asn (11), urcaue
#     (11), dir_mer (11), cerema (10), drieat_ut (8), service_navigation (7), drihl_ut (4), drihl (1), drieat (1)
#   Chambers and professional orders: medecins_dpt (102), fdc (94), fdapp (93), artisanat_dpt (93), batiment_dpt (84),
#     chambre_notaires (45), architectes_reg (25), comptables_reg (18), medecins_reg (15), batiment_reg (14),
#     artisanat_reg (12), veterinaire_reg (12), ctrc (11), pro_regl (9)
#   Other administrations: onac (103), ad (103), cirfa (101), cnfpt (101), cdg (97), ofii (32),
#     plateforme_naturalisation (31), cesr (22), dr_insee (21), prefecture_region (17), conseil_culture (3)
#   Others (long tail): sdac (100), bibli (97), carif_oref (19), dac (13), cnra (5)
# TODO - wiki fields needing other sources: ref:FR:franceservices (id_fs, data.gouv.fr "Liste des structures
#   labellisées France services"), ref:UAI (CIO, éducation nationale annuaire), local_authority:FR (EPCI),
#   townhall:type (mairie). Handled types without coordinates in the annuaire currently emit nothing:
#   mjd, tgi, ti, te, tribunal_commerce, cour_appel.
# TODO - dataset fields not yet used: url_service_public, code_insee_commune,
#   telephone_accessible (LSF/LPC/TIP), service public url (like a REF:FR:)?
# TODO handle the second file in the dataset for townall locations
