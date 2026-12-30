import re
from typing import Iterable

import reverse_geocoder

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.storepoint import StorepointSpider

CANADIAN_PROVINCE_CODES = {
    "ab": "AB",
    "alberta": "AB",
    "bc": "BC",
    "british columbia": "BC",
    "mb": "MB",
    "manitoba": "MB",
    "nb": "NB",
    "new brunswick": "NB",
    "nl": "NL",
    "newfoundland": "NL",
    "newfoundland and labrador": "NL",
    "ns": "NS",
    "nova scotia": "NS",
    "nt": "NT",
    "northwest territories": "NT",
    "nu": "NU",
    "nunavut": "NU",
    "on": "ON",
    "ont": "ON",
    "ontario": "ON",
    "ot": "ON",  # Storepoint uses OT for Ontario
    "pe": "PE",
    "prince edward island": "PE",
    "qc": "QC",
    "que": "QC",
    "quebec": "QC",
    "qb": "QC",  # Storepoint uses QB for Quebec
    "pq": "QC",
    "sk": "SK",
    "saskatchewan": "SK",
    "yt": "YT",
    "yukon": "YT",
}

_CANADIAN_PROVINCE_PATTERN = re.compile(
    r"^(?P<province>"
    + "|".join(re.escape(province) for province in sorted(CANADIAN_PROVINCE_CODES, key=len, reverse=True))
    + r")\.?(?:\s+(?P<postcode>.+))?$",
    re.IGNORECASE,
)


def compact_address_part(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def parse_canadian_address(address: str) -> dict[str, str | None] | None:
    """
    Storepoint repeats the city and postcode in the street field of Canadian
    addresses and uses non-standard province abbreviations (for example
    "Toronto, M4L1H5, Toronto, OT M4L1H5, Canada"). Split these addresses into
    fields and rebuild a clean full address.
    """
    parts = [part.strip() for part in address.split(",") if part.strip()]
    if len(parts) < 3 or parts[-1].lower() != "canada":
        return None

    parts.pop()  # country
    province_postcode = parts.pop()
    province_match = _CANADIAN_PROVINCE_PATTERN.match(province_postcode)
    if not province_match:
        return None

    state = CANADIAN_PROVINCE_CODES[province_match.group("province").lower()]
    postcode = (province_match.group("postcode") or "").strip().upper() or None
    city = parts.pop()
    city_key = compact_address_part(city)
    postcode_key = compact_address_part(postcode or "")

    def is_repeated_component(part: str) -> bool:
        if not part:
            return False
        if part.lower().rstrip(".") in CANADIAN_PROVINCE_CODES or part.lower() in {"na", "n/a"}:
            return True
        key = compact_address_part(part)
        if key == city_key or (postcode_key and key == postcode_key):
            return True
        if city_key and not re.search(r"\d", part) and key.endswith(city_key):
            return True
        component_match = _CANADIAN_PROVINCE_PATTERN.match(part)
        if component_match:
            component_postcode = (component_match.group("postcode") or "").strip()
            if not component_postcode or (postcode_key and compact_address_part(component_postcode) == postcode_key):
                return True
        return False

    while parts and is_repeated_component(parts[-1]):
        parts.pop()

    street_address = ", ".join(parts) or None
    state_postcode = f"{state} {postcode}" if postcode else state
    return {
        "addr_full": ", ".join(filter(None, [street_address, city, state_postcode, "Canada"])),
        "street_address": street_address,
        "city": city or None,
        "state": state,
        "postcode": postcode,
    }


class GongChaSpider(StorepointSpider):
    name = "gong_cha"
    item_attributes = {"brand": "Gong Cha", "brand_wikidata": "Q5581670"}
    key = "166d1c54519253"

    def parse_item(self, item: Feature, location: dict, **kwargs) -> Iterable[Feature]:
        if result := reverse_geocoder.get((float(item["lat"]), float(item["lon"])), mode=1, verbose=False):
            if result["cc"] == "KR":
                return  # South Korean locations are covered by the gong_cha_kr spider
        if (
            (address := item.get("addr_full"))
            and address.strip().lower().endswith(", canada")
            and (canadian_address := parse_canadian_address(address))
        ):
            item["addr_full"] = canadian_address["addr_full"]
            item["street_address"] = canadian_address["street_address"]
            item["city"] = canadian_address["city"]
            item["state"] = canadian_address["state"]
            item["postcode"] = canadian_address["postcode"]
            item["country"] = "CA"
        item["website"] = f"https://www.gong-cha.com/store-finder?l={location['id']}"
        item["branch"] = item.pop("name").removeprefix("Gong Cha ").removeprefix("Gong cha ")
        item["branch"] = re.sub(r" \(relocate(?:d)?(?: from [^)]+)?\)$", "", item["branch"], flags=re.I)
        apply_category(Categories.CAFE, item)
        yield item
