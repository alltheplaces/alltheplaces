import json
import re
from typing import Iterable
from urllib.parse import urlparse

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature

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


def is_anomalous_range(open_time: str, close_time: str) -> bool:
    """Return True if a time range looks like a data entry error.

    Anomalies: close <= open (except midnight close), or minutes outside
    {00, 15, 30, 45} (e.g. 08:59, 12:01, 13:58 are typos; :15/:45 are legit
    quarter-hour values common in France).
    """
    open_h, open_m = int(open_time.split(":")[0]), int(open_time.split(":")[1])
    close_h, close_m = int(close_time.split(":")[0]), int(close_time.split(":")[1])
    if open_m not in (0, 15, 30, 45) or close_m not in (0, 15, 30, 45):
        return True
    if (close_h, close_m) <= (open_h, open_m) and close_time != "00:00":
        return True
    return False


def parse_opening_hours(html: str) -> OpeningHours | None:
    """Parse the #allhoraires table. Returns None if no day has actual time ranges
    or if any range is anomalous (data entry error)."""
    m = re.search(r'id="allhoraires">(.*?)</div>', html, re.DOTALL)
    if not m:
        return None
    oh = OpeningHours()
    has_ranges = False
    has_anomaly = False
    # Split on <tr> opening tags: the source HTML has unclosed <tr> in the header
    # row, which would merge it with the Lundi row if using <tr>(.*?)</tr>.
    for row in re.split(r"<tr[^>]*>", m.group(1)):
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.DOTALL)
        if len(cells) < 3:
            continue
        day_raw = re.sub(r"<[^>]+>", "", cells[0]).strip().rstrip(" :")
        if not day_raw:
            continue  # header row (empty first cell)
        day_en = sanitise_day(day_raw, DAYS_FR)
        if not day_en:
            continue
        matin = parse_time_range(re.sub(r"<[^>]+>", "", cells[1]))
        aprem = parse_time_range(re.sub(r"<[^>]+>", "", cells[2]))
        if matin == "CLOSED" and aprem == "CLOSED":
            oh.set_closed(day_en)
        else:
            for session in (matin, aprem):
                if session and session != "CLOSED":
                    if is_anomalous_range(session[0], session[1]):
                        has_anomaly = True
                    oh.add_range(day_en, session[0], session[1])
                    has_ranges = True
    # Drop all hours if any anomaly detected, or if no real ranges published.
    if has_anomaly or not has_ranges:
        return None
    return oh


def extract_garden_store(html: str) -> dict | None:
    """Extract the GardenStore JSON-LD block from the page."""
    for ld_block in re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html, re.DOTALL):
        try:
            ld = json.loads(ld_block)
        except json.JSONDecodeError:
            continue
        if isinstance(ld, dict) and ld.get("@type") == "GardenStore":
            return ld
    return None


class Frp2iFRSpider(SitemapSpider):
    name = "frp2i_fr"
    sitemap_urls = ["https://www.frp2i.fr/revendeur-sitemap.xml"]
    sitemap_rules = [(r"/revendeur/[^/]+/$", "parse_detail")]
    # Réunion/Martinique/Saint Pierre et Miquelon stores need their own country codes;
    # let the reverse geocoder decide per store instead of assuming every item is "FR".
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True

    def parse_detail(self, response: TextResponse) -> Iterable[Feature]:
        html = response.text

        # Stable numeric ref from WordPress body class (matches the post ID)
        if not (m := re.search(r'<body[^>]*class="[^"]*postid-(\d+)', html)):
            return
        ref = m.group(1)

        # Name and coordinates from JSON-LD GardenStore
        ld = extract_garden_store(html)
        if not ld:
            return
        geo = ld.get("geo", {})
        item = Feature(
            ref=ref,
            name=ld.get("name"),
            lat=geo.get("latitude"),
            lon=geo.get("longitude"),
            website=response.url,
        )

        # Full street address: "14 CHEMIN DE CRIBOEUF 44160 PONTCHATEAU"
        # Postcode is the last 5-digit sequence; before is street, after is city.
        if m := re.search(r'fa-map-marker-alt"></i>\s*([^<]+)</p>', html):
            addr = m.group(1).strip()
            if pc_matches := list(re.finditer(r"\b(\d{5})\b", addr)):
                pc = pc_matches[-1]
                item["street_address"] = addr[: pc.start()].strip()
                item["postcode"] = pc.group(1)
                item["city"] = addr[pc.end() :].strip()

        # Phone
        if m := re.search(r'fa-phone"></i>\s*([^<]+)</p>', html):
            item["phone"] = m.group(1).strip()

        # Website: prefer the reseller's own site over the frp2i.fr directory page.
        # Reject social media domains and hostnames without a TLD.
        social_domains = {
            "linkedin.com",
            "facebook.com",
            "twitter.com",
            "x.com",
            "instagram.com",
            "youtube.com",
            "tiktok.com",
            "pinterest.com",
        }
        if m := re.search(r'href="([^"]+)"[^>]*class="[^"]*btn-site-single', html) or re.search(
            r'class="[^"]*btn-site-single[^"]*"[^>]*href="([^"]+)"', html
        ):
            url = m.group(1)
            hostname = (urlparse(url).hostname or "").lower().removeprefix("www.")
            if hostname and "." in hostname and hostname not in social_domains:
                item["website"] = url
            elif "linkedin.com" in hostname:
                item["extras"]["contact:linkedin"] = url

        # Facebook from JSON-LD sameAs (reseller-specific, not FRP2i footer links)
        same_as = ld.get("sameAs", [])
        if not isinstance(same_as, list):
            same_as = [same_as]
        for url in same_as:
            if url and "facebook.com" in url:
                item["facebook"] = url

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
