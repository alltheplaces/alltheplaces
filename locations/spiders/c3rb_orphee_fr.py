# This spider queries the multi-network backend API (SOAP wsOpac). Some
# networks are skipped because only the public front-end knows their branch
# locations, and some carry wrong data because only the front-end was ever
# updated. The backend is the only machine-readable source covering all
# networks at once, so this is the best that can be done as-is.
#
# Branches without coordinates are currently skipped entirely (no geocoding
# fallback). They could be re-added in the future if a consumer of this
# spider ever needs them.
import base64
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections.abc import AsyncIterator, Iterable
from datetime import datetime
from functools import partial
from html import unescape
from zoneinfo import ZoneInfo

from scrapy import Spider
from scrapy.exceptions import CannotResolveHostError
from scrapy.http import Request, Response
from scrapy.settings import default_settings

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, day_range, sanitise_day
from locations.items import Feature, set_temporarily_closed
from locations.pipelines.address_clean_up import merge_address_lines

CENTRAL_URL = "https://mabibli-update.c3rb.org/service.asmx"
NS_CENTRAL = "http://orphee/MaBibliWS"
NS_OPAC = "http://orphee/wsOpac/"
GETID_PARAMS = "<str>c3rbMaBibli</str><key>netpoint</key><ip></ip>"
REDIRECT_STATUSES = [301, 302, 303, 307, 308]

# Demo, test and debug networks of the platform itself.
EXCLUDED_NETWORK_RE = re.compile(r"démo|demo|test|debug|sandbox", re.IGNORECASE)

# Branches that are not permanent POIs: mobile libraries (bibliobus,
# biblioroule, médiabus) have no fixed address, and temporary structures
# (e.g. "Médiathèque provisoire" drive service) are not mapped either.
# ASCII host, no whitespace anywhere: rejects free-text portail values.
URL_RE = re.compile(r"^https?://[a-z0-9.-]+(?::\d+)?(?:/\S*)?$", re.IGNORECASE)

EXCLUDED_BRANCH_RE = re.compile(
    r"bibliobus|biblioroule|médiabus|mediabus|itinér|itinerant|mobile|camion|provisoire", re.IGNORECASE
)

# Full and abbreviated French day names ("Lundi", "lundis", "Mar.", "mer")
DAY_TOKEN = r"(?:lundis?|mardis?|mercredis?|jeudis?|vendredis?|samedi|dimanche|lun|mar|mer|jeu|ven|sam|dim)\.?"
DAY_NAME_RE = re.compile(rf"\b{DAY_TOKEN}(?![a-zà-ÿ])", re.IGNORECASE)
DAY_LINE_RE = re.compile(rf"^\s*[-•]?\s*{DAY_TOKEN}(?![a-zà-ÿ])", re.IGNORECASE)
# Text between two day names that makes them a range ("mardi au samedi")
DAY_RANGE_RE = re.compile(r"\s*(?:au|à|[-–—])\s*", re.IGNORECASE)
ABBREV_DAYS = {
    "lun": "lundi",
    "mar": "mardi",
    "mer": "mercredi",
    "jeu": "jeudi",
    "ven": "vendredi",
    "sam": "samedi",
    "dim": "dimanche",
}
# "14h-18h30", "14:00-18:30", "10H – 18H30", "de 10 h à 13 h", "15h / 18h"
# ("/" only between two bare times: "10h-12h / 14h-18h" is matched as two dash
# ranges first).
TIME_RANGE_RE = re.compile(
    # minutes must not be followed by digit/h/:, else "12h 13h30" parses as 12:13
    r"(\d{1,2})\s*(?:h|:)\s*(?:(\d{2})(?![\d:h]))?\s*(?:[-–—/]|à)\s*(\d{1,2})\s*(?:h|:)\s*(?:(\d{2})(?![\d:h]))?",
    re.IGNORECASE,
)
# Conditional openings ("1er et 3eme jeudi du mois", "dernier samedi du mois",
# "les 2ème et 4ème du mois") cannot be expressed as weekly opening_hours.
# One-off services ("permanence", "portage") are not opening hours either.
CONDITIONAL_RE = re.compile(
    r"\b\d+\s*(er|ère|eme|ème)\b|premier|dernier|chaque mois|du mois|tous les|sauf|permanence|portage",
    re.IGNORECASE,
)
# A calendar date on a single-day line means a one-off event, not a weekly
# schedule ("permanence du jeudi 31 décembre de 14h à 16h").
DATED_RE = re.compile(
    r"\b\d{1,2}/\d{1,2}\b|\b\d{1,2}\s+(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\b",
    re.IGNORECASE,
)
# Closures limited to school holidays are conditional, not weekly closures.
SCOLAIRE_RE = re.compile(r"vacances|congés\s+scolaires", re.IGNORECASE)
# Weekly closing day ("Lundi Fermé"). A digit before "fermé" means a dated
# exceptional closure ("jeudi 24 décembre 2026 ... boîte de retour fermée").
CLOSED_LINE_RE = re.compile(rf"^\s*(?:[-•]|du)?\s*{DAY_TOKEN}(?![a-zà-ÿ])[^0-9]*ferm", re.IGNORECASE)
# A real schedule header, unlike "Médiathèque X : Lundi ..." (another
# branch's sub-header).
HEADER_RE = re.compile(r"^\s*(horaires?|ouvertures?)\b", re.IGNORECASE)
FERM_LIST_RE = re.compile(r"^\s*ferm\w*\s+les\s+(.+)$", re.IGNORECASE)
FERM_LINE_RE = re.compile(r"^\s*ferm", re.IGNORECASE)

# Whole-library closures in the free-text hours, temporary ("fermée pour
# travaux", "fermeture jusqu'au...") or definitive ("fermée définitivement"):
# both are tagged temporarily closed. Verified against all 822 active
# branches: only 2 genuine hits, no false positives ("boîte de retour fermée
# du ..." does not match).
CLOSURE_RE = re.compile(
    r"ferm[eé]+e? (pour|à compter|jusqu|depuis|à partir du \d)"
    r"|fermeture (jusqu|à compter)"
    r"|dur[eé]e ind[eé]termin[eé]e"
    r"|d[eé]finitiv|cess[ée] d'activit|liquidat|ne reuvre|plus ouvert",
    re.IGNORECASE,
)


def iter_active_branches(bibs_xml: str) -> Iterable[dict]:
    for infos_bib in ET.fromstring(bibs_xml).iter("infos_bib"):
        branch = {child.tag: (child.text or "").strip() for child in infos_bib}
        if branch.get("actif", "").lower() in ("0", "false"):
            continue
        if EXCLUDED_BRANCH_RE.search(branch.get("nom") or "") or EXCLUDED_BRANCH_RE.search(branch.get("libelle") or ""):
            continue
        yield branch


def _day_from_token(token: str) -> str | None:
    token = token.lower().rstrip(".")
    return sanitise_day(ABBREV_DAYS.get(token, token).rstrip("s"), DAYS_FR)


def _append_day(days: list, day: str | None, gap: str) -> None:
    if not day:
        return
    if days and DAY_RANGE_RE.fullmatch(gap):
        days.extend(day_range(days[-1], day)[1:])
    else:
        days.append(day)


def _valid_range(groups) -> bool:
    o, om, c, cm = groups
    return int(om or 0) < 60 and int(cm or 0) < 60 and (int(o), int(om or 0)) < (int(c), int(cm or 0))


def _apply_ranges(oh: OpeningHours, days: list, ranges: list) -> bool:
    found = False
    for match in ranges:
        o, om, c, cm = match.groups()
        for day in days:
            oh.add_range(day, f"{int(o):02d}:{om or '00'}", f"{int(c):02d}:{cm or '00'}")
        if days:
            found = True
    return found


def _line_action(line: str, day_count: int, found: bool) -> str | None:
    # After the first day lines, a line with no day, no time range and not
    # starting with "ferm" is a new section header ("Horaires d'été"...).
    if found and not DAY_LINE_RE.match(line) and not TIME_RANGE_RE.search(line) and not FERM_LINE_RE.match(line):
        return "break"
    if CONDITIONAL_RE.search(line) or (DATED_RE.search(line) and day_count <= 1):
        return "skip"
    return None


def _apply_tokens(oh: OpeningHours, day_matches: list, ranges: list) -> tuple[list, bool]:
    tokens = sorted([(m.start(), "d", m) for m in day_matches] + [(m.start(), "r", m) for m in ranges])
    days = []
    found = False
    prev = None
    for _, kind, match in tokens:
        if kind == "d":
            day = _day_from_token(match.group(0))
            # consecutive day names form a group ("Mercredi et Vendredi")
            if prev and prev[0] == "d":
                _append_day(days, day, match.string[prev[1].end() : match.start()])
            else:
                days = [day] if day else []
        elif _apply_ranges(oh, days, [match]):
            found = True
        prev = (kind, match)
    return days, found


def _set_closed(oh: OpeningHours, line: str) -> bool:
    match = CLOSED_LINE_RE.match(line)
    ferm = None if match else FERM_LIST_RE.match(line)
    if not (match or ferm) or SCOLAIRE_RE.search(line):
        return False
    text = line[: line.lower().index("ferm")] if match else ferm.group(1)
    days = []
    end = 0
    for token in DAY_NAME_RE.finditer(text):
        _append_day(days, _day_from_token(token.group(0)), text[end : token.start()])
        end = token.end()
    for day in days:
        oh.set_closed(day)
    return bool(days)


class C3rbOrpheeFRSpider(Spider):
    name = "c3rb_orphee_fr"
    # The robots.txt of many small library sites is unreachable or broken
    # (503, DNS failure, timeout), which would block every SOAP POST to them.
    # Many old network sites no longer exist at all (DNS failure); retrying
    # them only wastes time and can push the run into the CI timeout.
    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        # Finish each network's request chain first, so items arrive early. The
        # default queue balances by domain, which ignores priority across networks.
        "DEPTH_PRIORITY": -1,
        "SCHEDULER_PRIORITY_QUEUE": "scrapy.pqueues.ScrapyPriorityQueue",
        "RETRY_EXCEPTIONS": tuple(e for e in default_settings.RETRY_EXCEPTIONS if e is not CannotResolveHostError),
    }

    def soap(self, url: str, ns: str, method: str, params: str, callback) -> Request:
        action = f"{ns}{method}" if ns.endswith("/") else f"{ns}/{method}"
        body = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
            "<soap:Body>"
            f'<{method} xmlns="{ns}">{params}</{method}>'
            "</soap:Body></soap:Envelope>"
        )
        return Request(
            url,
            method="POST",
            body=body.encode(),
            headers={
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPAction": f'"{action}"',
                "Authorization": "Basic " + base64.b64encode(b"c3rb:js2pWBH24P_We5CQ").decode(),
            },
            callback=self.handle_soap,
            meta={
                "dont_redirect": True,
                "handle_httpstatus_list": REDIRECT_STATUSES,
                "callback": callback,
            },
        )

    async def start(self) -> AsyncIterator[Request]:
        # Central directory uses a daily password: sha1("mabibli" + dd/mm/yyyy + "orphee")
        date = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d/%m/%Y")
        password = hashlib.sha1(f"mabibli{date}orphee".encode()).hexdigest()
        request = self.soap(CENTRAL_URL, NS_CENTRAL, "getJsonByKey", "<key>ws</key>", self.parse_networks)
        request.headers["Authorization"] = "Basic " + base64.b64encode(f"bib3000:{password}".encode()).decode()
        yield request

    def handle_soap(self, response: Response) -> Iterable:
        # ASP.NET answers POST with a redirect to the canonical URL; keep POSTing.
        if response.status in REDIRECT_STATUSES:
            location = response.headers["Location"].decode()
            yield response.request.replace(url=response.urljoin(location))
            return
        yield from response.meta["callback"](response)

    def soap_text(self, response: Response, tag: str) -> str:
        text = response.xpath(f"//*[local-name()='{tag}']/text()").get()
        return unescape(text) if text else ""

    def keep_network(self, network: dict) -> bool:
        if not network.get("visible") or network.get("debug"):
            return False
        label = f"{network.get('nom') or ''} {network.get('url') or ''}"
        return not EXCLUDED_NETWORK_RE.search(label)

    def parse_networks(self, response: Response) -> Iterable[Request]:
        networks = json.loads(self.soap_text(response, "getJsonByKeyResult"))
        for network in (n for n in networks if self.keep_network(n)):
            yield self.soap(
                network["url"],
                NS_OPAC,
                "GetId",
                GETID_PARAMS,
                partial(self.parse_get_id, network=network),
            )

    def parse_get_id(self, response: Response, network: dict) -> Iterable[Request]:
        yield self.soap(response.url, NS_OPAC, "getVersion", "", partial(self.parse_version, network=network))

    def parse_version(self, response: Response, network: dict) -> Iterable[Request]:
        version_xml = self.soap_text(response, "getVersionResult")
        match = re.search(r"<no_site>\s*(?:<!\[CDATA\[)?\s*([^<\]]+)", version_xml)
        site = match.group(1) if match else "1"
        yield self.soap(
            response.url,
            NS_OPAC,
            "GetInfoBibs",
            f"<site>{site}</site>",
            partial(self.parse_bibs, network=network),
        )

    def parse_bibs(self, response: Response, network: dict) -> Iterable[Feature]:
        branches = list(iter_active_branches(self.soap_text(response, "GetInfoBibsResult")))
        single_branch = len(branches) == 1
        geocoded = [
            (b, coords) for b in branches if (coords := self.fix_coords(b.get("latitude"), b.get("longitude"), network))
        ]
        if not geocoded:
            # No branch is geocoded: emit a single point at the network HQ,
            # labelled with the main branch (code 0 if it has an address, else code 1).
            main = next((b for b in branches if b.get("code") == "0" and b.get("adr")), None) or next(
                (b for b in branches if b.get("code") == "1"), None
            )
            hq_coords = self.fix_coords(network.get("latitude"), network.get("longitude"), network)
            if main and hq_coords:
                yield self.make_feature(network, main, f"{network['id']}-hq", single_branch, hq_coords)
            return
        # code=0 is the network pseudo-entry: skip it when it duplicates the
        # coordinates of a real branch
        real_coords = {coords for b, coords in geocoded if b.get("code") != "0"}
        for branch, coords in geocoded:
            if branch.get("code") == "0" and coords in real_coords:
                continue
            yield self.make_feature(network, branch, f"{network['id']}-{branch.get('code', '')}", single_branch, coords)

    def fix_coords(self, lat: str | None, lon: str | None, network: dict) -> tuple[float, float] | None:
        try:
            la, lo = float(lat), float(lon)
        except (TypeError, ValueError):
            return None
        if not (-90 <= la <= 90 and -180 <= lo <= 180):
            if -90 <= lo <= 90 and -180 <= la <= 180:
                la, lo = lo, la
            else:
                return None
        # Some networks return branch coordinates swapped: if the swapped pair
        # is much closer to the network HQ (central directory coords), swap.
        try:
            rla, rlo = float(network["latitude"]), float(network["longitude"])
        except (KeyError, TypeError, ValueError):
            return (la, lo)
        if (la - rla) ** 2 + (lo - rlo) ** 2 > 25 * ((lo - rla) ** 2 + (la - rlo) ** 2):
            la, lo = lo, la
        return (la, lo)

    def make_feature(
        self,
        network: dict,
        branch: dict,
        ref: str,
        single_branch: bool,
        coords: tuple[float, float],
    ) -> Feature:
        item = Feature()
        item["ref"] = ref
        item["name"] = branch.get("nom") or branch.get("libelle")
        item["street_address"] = merge_address_lines([branch.get("adr"), branch.get("adr2")])
        item["postcode"] = branch.get("cp")
        item["city"] = branch.get("ville")
        item["phone"] = branch.get("tel")
        item["email"] = branch.get("courriel")
        portail = branch.get("portail") or ""
        if not portail.startswith("http"):
            portail = f"https://{portail}"
        # The portail field sometimes holds free text instead of a URL
        # (e.g. "médiathèque Aniche"); only keep plausible URLs.
        if URL_RE.match(portail):
            item["website"] = portail
        if branch.get("facebook"):
            item["extras"]["contact:facebook"] = branch["facebook"]
        # operator is redundant when the network has a single branch
        if not single_branch:
            item["operator"] = network.get("nom")
        item["lat"], item["lon"] = coords
        if CLOSURE_RE.search(branch.get("horaires") or ""):
            set_temporarily_closed(item)
        else:
            hours = self.parse_opening_hours(branch.get("horaires"))
            if hours:
                item["opening_hours"] = hours
        if "ludoth" in (item["name"] or "").lower():
            apply_category(Categories.TOY_LIBRARY, item)
        else:
            apply_category(Categories.LIBRARY, item)
        return item

    def parse_opening_hours(self, text: str | None) -> OpeningHours | None:
        if not text:
            return None
        # Free text, one or several days per line ("Mardi 9h30-18h, Mercredi et
        # Vendredi 9h30-12h/13h30-18h", "Mar. 12h-18h // Mer. 10h-12h"), or the
        # day on one line and its hours on the next ("Mardi\n13h30-18h00").
        # Lines too complex to parse reliably are skipped entirely rather
        # than parsed wrongly.
        oh = OpeningHours()
        found = False
        current_days = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            day_matches = list(DAY_NAME_RE.finditer(line))
            action = _line_action(line, len(day_matches), found)
            if action == "break":
                break
            if action == "skip":
                continue
            ranges = [m for m in TIME_RANGE_RE.finditer(line) if _valid_range(m.groups())]
            if not day_matches:
                # Hours-only line: they belong to the last day group seen.
                if _apply_ranges(oh, current_days, ranges):
                    found = True
                continue
            prefix = line[: day_matches[0].start()]
            if ":" in prefix and not HEADER_RE.match(prefix):
                if found:
                    break
                continue
            days, got = _apply_tokens(oh, day_matches, ranges)
            if got:
                found = True
            if ranges:
                current_days = days
            elif days:
                if _set_closed(oh, line):
                    found = True
                else:
                    # Day-only line: its hours may follow on the next line.
                    current_days = days
        return oh if found else None
