import hashlib
import hmac
import json
import re
from collections.abc import AsyncIterator, Iterable
from datetime import datetime, timezone
from unicodedata import normalize
from urllib.parse import urlparse

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature, set_temporarily_closed

# The standard opening_hours field ignores week parity, so when the free text
# mentions an alternating-week schedule, no opening_hours tag is emitted.
ALTERNATION_RE = re.compile(
    r"semaine sur deux|1 semaine sur 2|une semaine sur 2|quinzaine"
    r"|semaines? (paires|impaires)|toutes les deux semaines|semaine (paire|impaire)",
    re.IGNORECASE,
)

# Demo, test and template networks of the Decalog platform itself, plus a few
# non-library institutions present in the app (schools/universities are kept).
EXCLUDED_NETWORK_RE = re.compile(
    r"\b(démo|demo|test|qa|copie|clone|gabarit|ori)\b|sandbox|CE RATP|CSE|automobile club",
    re.IGNORECASE,
)

# Mobile libraries (bibliobus, biblioroule, médiabus) have no fixed address
# and are not mapped as POIs. "Point lecture" is a small fixed branch: kept.
ITINERANT_RE = re.compile(r"bibliobus|biblioroule|médiabus|mediabus|itinér|itinerant|mobile|camion", re.IGNORECASE)

# Genuine closures of the whole library ("fermée pour travaux", "fermée à
# compter du...", "fermeture jusqu'au...", "fermée à partir du <date> pour
# une durée indéterminée"). Weekly closing days, public holidays, exceptional
# closures and daily closing times ("fermée à partir de 16h") do not count.
TEMP_CLOSED_RE = re.compile(
    r"ferm[eé]+s? (pour|à compter|jusqu|depuis|à partir du \d)"
    r"|fermeture (jusqu|à compter)"
    r"|dur[eé]e ind[eé]termin[eé]e",
    re.IGNORECASE,
)

# Unedited placeholder records (e.g. Rambouillet's "A_EDITER - Mairie ..."):
# no real street address, all sharing the town hall's phone and coordinates.
PLACEHOLDER_ADDRESS_RE = re.compile(r"a\s*_?\s*[eé]dit", re.IGNORECASE)

# Country names as returned by the API that the country pipeline cannot map.
COUNTRY_CODES = {
    "france": "FR",
    "guadeloupe": "FR",
    "nouvelle-caledonie": "FR",
    "belgique": "BE",
    "suisse": "CH",
    "liban": "LB",
    "algerie": "DZ",
    "maroc": "MA",
    "tunisie": "TN",
    "roumanie": "RO",
    "russie": "RU",
    "federation de russie": "RU",
    "serbie-et-montenegro": "RS",
    "egypte": "EG",
    "hongrie": "HU",
    "grece": "GR",
    "allemagne": "DE",
    "iran": "IR",
    "portugal": "PT",
    "moldavie": "MD",
    "afghanistan": "AF",
    "espagne": "ES",
    "italie": "IT",
    "luxembourg": "LU",
    "canada": "CA",
    "royaume-uni": "GB",
    "etats-unis": "US",
}


class DecalogSpider(Spider):
    name = "decalog"
    base_url = "https://api-bibenpoche.client.bibenligne.fr"

    def api_key(self) -> str:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return hmac.new(("MobileAPIDecalog" + date).encode(), b"API_client", hashlib.sha1).hexdigest()

    def request(self, url: str, callback) -> Request:
        return Request(url, headers={"ApiKey": self.api_key()}, callback=callback)

    async def start(self) -> AsyncIterator[Request]:
        yield self.request(f"{self.base_url}/network/search?application=bibenpoche&allfields=", self.parse_networks)

    def parse_networks(self, response: Response) -> Iterable[Request]:
        networks = response.json()["data"]["networks"]
        for network in networks:
            label = f"{network.get('institutionName') or ''} {network.get('url') or ''}"
            if EXCLUDED_NETWORK_RE.search(label):
                continue
            yield self.request(
                f"{self.base_url}/network/{network['institution']}?getLibraryList=true",
                self.parse_network,
            )

    def parse_network(self, response: Response) -> Iterable[Feature]:
        data = response.json()["data"]
        operator = data.get("institutionName")
        website = data.get("url")
        if website and not website.startswith("http"):
            website = "https://" + website
        for library in data.get("libraries", []):
            if ITINERANT_RE.search(library.get("name") or ""):
                continue
            if PLACEHOLDER_ADDRESS_RE.search(library.get("postal_address") or ""):
                continue
            item = Feature()
            item["ref"] = str(library["id"])
            item["name"] = library["name"]
            item["street_address"] = library.get("postal_address")
            item["postcode"] = library.get("zipcode")
            item["city"] = library.get("locality")
            country = library.get("country") or ""
            key = normalize("NFKD", country).encode("ascii", "ignore").decode().lower()
            item["country"] = COUNTRY_CODES.get(key, country)
            if library.get("gps"):
                lat, lon = library["gps"].split()
                item["lat"] = lat
                item["lon"] = lon
            item["phone"] = library.get("phone")
            item["email"] = library.get("mail")
            # decalog.net hosts the vendor's generic placeholder photos
            # (images_bib.jpg, Fond.jpg), not real per-library photos.
            if (img := library.get("img")) and img.startswith("http") and "decalog.net" not in img:
                item["image"] = img
            if operator:
                item["operator"] = operator
            if website:
                item["website"] = website
            # external_links holds per-library URLs: presentation pages on the
            # network's own site become website (highest priority), any other
            # link is the fallback, social profiles go to contact extras.
            library_website = None
            for url in re.findall(r"https?://[^\s,\"]+", library.get("external_links") or ""):
                host = urlparse(url).netloc.lower()
                if "facebook.com" in host:
                    item["extras"]["contact:facebook"] = url
                elif "instagram.com" in host:
                    item["extras"]["contact:instagram"] = url
                elif website and urlparse(website).netloc.lower() in host:
                    library_website = url
                else:
                    library_website = library_website or url
            if library_website:
                item["website"] = library_website
            details = library.get("opening_hours_details") or ""
            if not ALTERNATION_RE.search(details):
                oh = self.parse_opening_hours(library.get("opening_hours"))
                if oh:
                    item["opening_hours"] = oh
            if TEMP_CLOSED_RE.search(details):
                set_temporarily_closed(item)
            if "ludoth" in item["name"].lower():
                apply_category(Categories.TOY_LIBRARY, item)
            else:
                apply_category(Categories.LIBRARY, item)
            yield item

    def parse_opening_hours(self, opening_hours: str | None) -> OpeningHours | None:
        if not opening_hours:
            return None
        oh = OpeningHours()
        hours = json.loads(opening_hours)
        if not isinstance(hours, dict):
            return None
        for day, slots in hours.items():
            ranges = []
            for part in ("m", "a"):
                slot = slots.get(part) or {}
                open_time, close_time = slot.get("o"), slot.get("c")
                if (
                    open_time
                    and close_time
                    and open_time != close_time
                    and (open_time, close_time) != ("00:00", "00:00")
                ):
                    ranges.append((open_time, close_time))
            # merge contiguous morning/afternoon slots (10:00-12:00 + 12:00-16:00)
            if len(ranges) == 2 and ranges[0][1] == ranges[1][0]:
                ranges = [(ranges[0][0], ranges[1][1])]
            for open_time, close_time in ranges:
                oh.add_range(day, open_time, close_time)
            if not ranges:
                oh.set_closed(day)
        return oh if oh else None
