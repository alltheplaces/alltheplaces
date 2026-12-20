import json
import re
from typing import Any, AsyncIterator, Iterable
from urllib.parse import urlparse

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature

API_URL = (
    "https://www.frp2i.fr/wp-content/themes/frp2i/inc/searchEngine/traitement/revendeur.php"
    "?critere=a%3A1%3A%7Bs%3A7%3A%22critere%22%3Ba%3A1%3A%7Bi%3A0%3Ba%3A4%3A%7Bs%3A4%3A%22type%22%3Bs%3A8%3A%22postType%22%3Bs%3A15%3A%22valeurRecherche%22%3Ba%3A1%3A%7Bi%3A0%3Ba%3A2%3A%7Bi%3A0%3Bs%3A9%3A%22revendeur%22%3Bi%3A1%3Bs%3A10%3A%22Revendeurs%22%3B%7D%7Ds%3A17%3A%22intituleRecherche%22%3Bs%3A0%3A%22%22%3Bs%3A14%3A%22nomVariableGet%22%3Bs%3A2%3A%22pt%22%3B%7D%7D%7D"
    "&posts_per_page=500"
)

# Maps specialty pictogram names to electronics_repair device tags.
# Only unambiguous device-repair specialties are mapped; IT service
# categories (Reseaux, Services, Securite, Logiciels, Impression, etc.)
# are not device repairs and are intentionally omitted.
PICTOGRAM_TO_DEVICES = {
    "Depannage": ["computer"],
    "Serveurs": ["computer"],
    "Telephonie": ["phone"],
}


def parse_time_range(text: str) -> tuple[str, str] | str | None:
    """Parse one hours table cell. Returns (open, close), 'CLOSED', or None to skip."""
    text = text.strip()
    if not text or text == "-":
        return None
    if "fermé" in text.lower() or "ferme" in text.lower():
        return "CLOSED"
    if "rendez-vous" in text.lower() or "rdv" in text.lower():
        return None
    # Normalise French time formats: "09h00" → "09:00", "14h" → "14:00"
    normalized = re.sub(r"(\d{1,2})h(\d{2})?", lambda m: f"{m.group(1)}:{m.group(2) or '00'}", text)
    if m := re.match(r"^(\d{1,2}:\d{2})-(\d{1,2}:\d{2})$", normalized):
        return (m.group(1), m.group(2))
    # Incomplete range (missing start or end) — skip rather than fabricate.
    return None


def parse_opening_hours(html: str) -> OpeningHours | None:
    """Parse the #allhoraires table. Returns None if no day has actual time ranges."""
    m = re.search(r'id="allhoraires">(.*?)</div>', html, re.DOTALL)
    if not m:
        return None
    oh = OpeningHours()
    has_ranges = False
    for row in re.findall(r"<tr>(.*?)</tr>", m.group(1), re.DOTALL):
        if "matin" in row or "apres" in row:
            continue
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.DOTALL)
        if len(cells) < 3:
            continue
        day_en = sanitise_day(re.sub(r"<[^>]+>", "", cells[0]).strip().rstrip(" :"), DAYS_FR)
        if not day_en:
            continue
        matin = parse_time_range(re.sub(r"<[^>]+>", "", cells[1]))
        aprem = parse_time_range(re.sub(r"<[^>]+>", "", cells[2]))
        if matin == "CLOSED" and aprem == "CLOSED":
            oh.set_closed(day_en)
        else:
            for session in (matin, aprem):
                if session and session != "CLOSED":
                    oh.add_range(day_en, session[0], session[1])
                    has_ranges = True
    # An all-closed table means "hours not published", not "permanently closed".
    return oh if has_ranges else None


def extract_facebook(html: str) -> str | None:
    """Extract reseller's Facebook URL from JSON-LD sameAs (not FRP2i footer links)."""
    for ld_block in re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.DOTALL):
        try:
            ld = json.loads(ld_block)
        except json.JSONDecodeError:
            continue
        if not isinstance(ld, dict) or ld.get("@type") != "GardenStore":
            continue
        same_as = ld.get("sameAs", [])
        if not isinstance(same_as, list):
            same_as = [same_as]
        for url in same_as:
            if url and "facebook.com" in url:
                return url
    return None


class Frp2iFRSpider(Spider):
    name = "frp2i_fr"
    # Réunion/Martinique/Saint Pierre et Miquelon stores need their own country codes;
    # let the reverse geocoder decide per store instead of assuming every item is "FR".
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True
    # robots.txt only disallows /wp-admin/, which we don't need.
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[Request]:
        yield Request(API_URL, callback=self.parse_listing)

    def parse_listing(self, response: TextResponse) -> Iterable[Request]:
        for annonce in response.json()["annonces"]:
            html = annonce.get("html", "")
            if not html:
                continue  # Skip "Emplacement exact de votre recherche" UI marker
            if not (m := re.search(r'href="(https://www\.frp2i\.fr/revendeur/[^"]+)"', html)):
                continue
            yield Request(
                m.group(1),
                callback=self.parse_detail,
                cb_kwargs={
                    "ref": str(annonce["id"]),
                    "name": annonce["title"],
                    "lat": annonce["lat"],
                    "lon": annonce["lng"],
                    "listing_html": html,
                },
            )

    def parse_detail(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        item = Feature(
            ref=kwargs["ref"],
            name=kwargs["name"],
            lat=kwargs["lat"],
            lon=kwargs["lon"],
        )
        html = response.text

        # City/postcode/phone from listing HTML (fallback if detail page lacks them)
        listing_html = kwargs["listing_html"]
        if m := re.search(r"&nbsp;([^<]+?)\s*\((\d{4,5})\)", listing_html):
            item["city"] = m.group(1).strip()
            item["postcode"] = m.group(2)
        if m := re.search(r'fa-phone"></i>\s*([^<]+?)\s*<', listing_html):
            item["phone"] = m.group(1).strip()

        # Full street address: "14 CHEMIN DE CRIBOEUF 44160 PONTCHATEAU"
        # Postcode is the last 5-digit sequence; before is street, after is city.
        if m := re.search(r'fa-map-marker-alt"></i>\s*([^<]+)</p>', html):
            addr = m.group(1).strip()
            if pc_matches := list(re.finditer(r"\b(\d{5})\b", addr)):
                pc = pc_matches[-1]
                item["street_address"] = addr[: pc.start()].strip()
                item["postcode"] = pc.group(1)
                item["city"] = addr[pc.end() :].strip()

        # Phone from detail page (overrides listing if present)
        if m := re.search(r'fa-phone"></i>\s*([^<]+)</p>', html):
            item["phone"] = m.group(1).strip()

        # Website: prefer the reseller's own site over the frp2i.fr directory page
        ext_site = None
        if m := re.search(r'href="([^"]+)"[^>]*class="[^"]*btn-site-single', html) or re.search(
            r'class="[^"]*btn-site-single[^"]*"[^>]*href="([^"]+)"', html
        ):
            ext_site = m.group(1)
        item["website"] = ext_site if ext_site and urlparse(ext_site).hostname else response.url

        if facebook := extract_facebook(html):
            item["facebook"] = facebook

        if oh := parse_opening_hours(html):
            item["opening_hours"] = oh

        # Specialty pictograms → electronics_repair device tags.
        # All FRP2i resellers repair computers at minimum.
        devices: set[str] = {"computer"}
        for picto in re.findall(r"Pictogramme_([A-Za-z]+)\.png", html, re.IGNORECASE):
            devices.update(PICTOGRAM_TO_DEVICES.get(picto, []))
        apply_category(Categories.CRAFT_ELECTRONICS_REPAIR, item)
        item["extras"]["electronics_repair"] = ";".join(sorted(devices))
        item["extras"]["computer:repair"] = "yes"
        if "phone" in devices:
            item["extras"]["mobile_phone:repair"] = "yes"

        # Language flags (French is implicit for a French directory)
        for lang in set(re.findall(r"flags/([A-Z]{2})\.png", html)) - {"FR"}:
            item["extras"][f"language:{lang.lower()}"] = "yes"

        yield item
