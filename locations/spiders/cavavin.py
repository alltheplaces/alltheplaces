import re
from typing import Iterable
from urllib.parse import unquote

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

COUNTRY_CODES = {
    "Belgique": "BE",
    "Congo-Brazzaville": "CG",
    "Congo-Kinshasa": "CD",
    "Côte d’Ivoire": "CI",
    "France": "FR",
    "Guyane française": "GF",
    "Irlande": "IE",
    "La Réunion": "RE",
    "Maroc": "MA",
    "Pays-Bas": "NL",
    "Royaume-Uni": "GB",
    "Suisse": "CH",
}

HOURS_FIELDS = [
    ("field_hours_monday", "Mo"),
    ("field_hours_tuesday", "Tu"),
    ("field_hours_wednesday", "We"),
    ("field_hours_thursday", "Th"),
    ("field_hours_friday", "Fr"),
    ("field_hours_saturday", "Sa"),
    ("field_hours_sunday", "Su"),
]


class CavavinSpider(JSONBlobSpider):
    name = "cavavin"
    start_urls = ["https://www.cavavin.co/api/stores"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = feature["nid"]
        item["lat"] = feature["field_coord_gps"]
        item["lon"] = feature["field_coord_gps_1"]
        item["street_address"] = feature["field_adresse_address_line1"]
        item["city"] = feature["field_adresse_locality"]
        item["postcode"] = feature["field_adresse_postal_code"]
        item["country"] = COUNTRY_CODES[feature["field_adresse_country_code"]]
        if site := feature["field_site_web"]:
            site = re.sub(r"^(https?)?//", r"\1://", site)
            item["website"] = site if "://" in site else f"https://{site}"
        else:
            item["website"] = feature["view_node"]
        item["email"] = feature["field_mag_email"]
        if phone := re.search(r"tel:([^\"]+)", feature["field_phone"]):
            item["phone"] = unquote(phone.group(1))
        if picture := feature["field_mag_picture"]:
            item["image"] = response.urljoin(picture)
        if branch := item.pop("name", ""):
            branch = re.sub(r"(?i)^CAVAVIN\s*-?\s*", "", branch)
            item["branch"] = re.sub(r"(?i)^The Wh?ine Shop\s*-?\s*", "", branch).strip()
        if re.match(r"(?i)^L&#039;Art du [Vv]in", feature["title"]):
            # Partner stores in Morocco operate under their own brand.
            item["brand"] = item["name"] = "L'Art du Vin"
        else:
            item["brand"] = item["name"] = "Cavavin"
            item["brand_wikidata"] = "Q36017956"
        if any((feature.get(field) or "").strip() for field, _ in HOURS_FIELDS):
            item["opening_hours"] = oh = OpeningHours()
            for field, day in HOURS_FIELDS:
                value = (feature.get(field) or "").strip()
                if not value:
                    continue
                if re.match(r"(?i)^(f[eé]rm|closed)", value):
                    oh.set_closed(day)
                    continue
                value = value.replace("–", "-").replace(".", "")
                value = re.sub(r"\s+(?:et|puis)\s+", "/", value, flags=re.I)
                value = re.sub(r"\b(\d{2})0\s*[hH:]", r"\1:", value)
                value = re.sub(r"(\d)\s*[hH]\s*(\d{2})", r"\1:\2", value)
                value = re.sub(r"(\d)\s*[hH]\s*(\d)(?!\d)", r"\g<1>:\g<2>0", value)
                value = re.sub(r"(\d)\s*[hH](?![\d:])", r"\g<1>:00", value)
                oh.add_ranges_from_string(f"{day} {value}")
        apply_category(Categories.SHOP_ALCOHOL, item)
        yield item
