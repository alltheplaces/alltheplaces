import html
import json
import re
import unicodedata
from typing import Iterable

from scrapy import Spider
from scrapy.http import FormRequest, TextResponse
from scrapy.selector import Selector

from locations.categories import Categories, apply_category
from locations.items import Feature

DEPARTMENT_NAMES = (
    "Ain",
    "Aisne",
    "Allier",
    "Alpes-de-Haute-Provence",
    "Hautes-Alpes",
    "Alpes-Maritimes",
    "Ardèche",
    "Ardennes",
    "Ariège",
    "Aube",
    "Aude",
    "Aveyron",
    "Bouches-du-Rhône",
    "Calvados",
    "Cantal",
    "Charente",
    "Charente-Maritime",
    "Cher",
    "Corrèze",
    "Corse-du-Sud",
    "Haute-Corse",
    "Côte-d'Or",
    "Côtes-d'Armor",
    "Creuse",
    "Dordogne",
    "Doubs",
    "Drôme",
    "Eure",
    "Eure-et-Loir",
    "Finistère",
    "Gard",
    "Haute-Garonne",
    "Gers",
    "Gironde",
    "Hérault",
    "Ille-et-Vilaine",
    "Indre",
    "Indre-et-Loire",
    "Isère",
    "Jura",
    "Landes",
    "Loir-et-Cher",
    "Loire",
    "Haute-Loire",
    "Loire-Atlantique",
    "Loiret",
    "Lot",
    "Lot-et-Garonne",
    "Lozère",
    "Maine-et-Loire",
    "Manche",
    "Marne",
    "Haute-Marne",
    "Mayenne",
    "Meurthe-et-Moselle",
    "Meuse",
    "Morbihan",
    "Moselle",
    "Nièvre",
    "Nord",
    "Oise",
    "Orne",
    "Pas-de-Calais",
    "Puy-de-Dôme",
    "Pyrénées-Atlantiques",
    "Hautes-Pyrénées",
    "Pyrénées-Orientales",
    "Bas-Rhin",
    "Haut-Rhin",
    "Rhône",
    "Haute-Saône",
    "Saône-et-Loire",
    "Sarthe",
    "Savoie",
    "Haute-Savoie",
    "Paris",
    "Seine-Maritime",
    "Seine-et-Marne",
    "Yvelines",
    "Deux-Sèvres",
    "Somme",
    "Tarn",
    "Tarn-et-Garonne",
    "Var",
    "Vaucluse",
    "Vendée",
    "Vienne",
    "Haute-Vienne",
    "Vosges",
    "Yonne",
    "Territoire de Belfort",
    "Essonne",
    "Hauts-de-Seine",
    "Seine-Saint-Denis",
    "Val-de-Marne",
    "Val-d'Oise",
    "Guadeloupe",
    "Martinique",
    "Guyane",
    "La Réunion",
    "Mayotte",
)

SEARCH_OVERRIDES = {"Indre-et-Loire": "Indre-et-Loire, France", "Guadeloupe": "Basse-Terre"}
DOM_COUNTRY = {"Guadeloupe": "GP", "Martinique": "MQ", "Guyane": "GF", "La Réunion": "RE", "Mayotte": "YT"}

# Mobile teams and home distributions are out of scope; static HQ and
# logistics warehouses are kept.
EXCLUDED_KEYWORDS = (
    "itinerant",
    "camion",
    "maraude",
    "mobil",
    "gens de la rue",
    "domicile",
    "chez l",
)

POSTCODE_CITY_RE = re.compile(r"^(\d{5})\s*-\s*(.+)$")


class RestosDuCoeurFRSpider(Spider):
    name = "restos_du_coeur_fr"
    item_attributes = {"operator": "Les Restos du Cœur", "operator_wikidata": "Q171205"}

    async def start(self) -> Iterable[FormRequest]:
        for name in DEPARTMENT_NAMES:
            yield FormRequest(
                "https://www.restosducoeur.org/wp-admin/admin-ajax.php",
                formdata={
                    "action": "pit_associations_search",
                    "search": SEARCH_OVERRIDES.get(name, name),
                    "view": "map",
                },
                meta={"country": DOM_COUNTRY.get(name, "FR")},
            )

    # The global AJAX blob carries ref/name/lat/lng/address only. Each centre
    # also has a detail page on its department subdomain
    # (adXX.restosducoeur.org/centres-departementaux/<slug>/) with opening
    # hours, phone and target public — not scraped here (~2600 extra requests).
    def parse(self, response: TextResponse) -> Iterable[Feature]:
        blob = response.xpath('//script[@id="pit-associations-json"]/text()').get()
        if not blob:
            return
        for ref, loc in json.loads(blob).items():
            title = html.unescape(loc["title"])
            flat = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
            if any(k in flat for k in EXCLUDED_KEYWORDS):
                continue
            item = Feature(
                ref=ref,
                name=title,
                lat=float(loc["lat"]),
                lon=float(loc["lng"]),
                country=response.meta["country"],
            )
            lines = [
                t.strip()
                for t in Selector(text=loc["htmlpopup"]).xpath("//address//text()").getall()
                if t.strip() and "Site :" not in t and "Voir la fiche" not in t
            ]
            for i, line in enumerate(lines):
                if m := POSTCODE_CITY_RE.match(line):
                    item["postcode"] = m.group(1)
                    item["city"] = m.group(2)
                    del lines[i]
                    break
            if lines:
                item["street_address"] = lines[0]
            apply_category(Categories.SOCIAL_FACILITY_FOOD_BANK, item)
            yield item
