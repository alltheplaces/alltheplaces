import re
from typing import Iterable
from urllib.parse import urlparse

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature, SocialMedia, set_social_media
from locations.linked_data_parser import LinkedDataParser

# Only device-repair specialties are mapped; IT service categories are not device repairs.
PICTOGRAM_TO_DEVICES = {
    "Depannage": ["computer"],
    "Serveurs": ["computer"],
    "Telephonie": ["phone"],
}

SOCIAL_DOMAINS = {
    "linkedin.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "youtube.com",
    "tiktok.com",
    "pinterest.com",
}


def parse_time_range(text: str) -> tuple[str, str] | str | None:
    text = text.strip()
    if not text or text == "-":
        return None
    if "ferm" in text.lower():
        return "CLOSED"
    if "rendez-vous" in text.lower() or "rdv" in text.lower():
        return None
    normalized = re.sub(r"(\d{1,2})h(\d{2})?", lambda m: f"{m.group(1)}:{m.group(2) or '00'}", text)
    if m := re.match(r"^(\d{1,2}:\d{2})-(\d{1,2}:\d{2})$", normalized):
        return (m.group(1), m.group(2))
    return None


def is_anomalous_range(open_time: str, close_time: str) -> bool:
    oh, om = map(int, open_time.split(":"))
    ch, cm = map(int, close_time.split(":"))
    if om not in (0, 15, 30, 45) or cm not in (0, 15, 30, 45):
        return True
    return (ch, cm) <= (oh, om) and close_time != "00:00"


def parse_opening_hours(html: str) -> OpeningHours | None:
    m = re.search(r'id="allhoraires">(.*?)</div>', html, re.DOTALL)
    if not m:
        return None
    oh = OpeningHours()
    has_ranges = False
    has_anomaly = False
    # Split on <tr opening tags: unclosed <tr> in header merges with Lundi row if using <tr>(.*?)</tr>.
    for row in re.split(r"<tr[^>]*>", m.group(1)):
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.DOTALL)
        if len(cells) < 3:
            continue
        day_raw = re.sub(r"<[^>]+>", "", cells[0]).strip().rstrip(" :")
        if not day_raw:
            continue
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
    if has_anomaly or not has_ranges:
        return None
    return oh


class Frp2iFRSpider(SitemapSpider):
    name = "frp2i_fr"
    sitemap_urls = ["https://www.frp2i.fr/revendeur-sitemap.xml"]
    sitemap_rules = [(r"/revendeur/[^/]+/$", "parse_detail")]
    # Overseas territories (RE, MQ, PM) need per-store country; don't assume FR from name or domain.
    skip_auto_cc_spider_name = True
    skip_auto_cc_domain = True

    def parse_detail(self, response: TextResponse) -> Iterable[Feature]:
        html = response.text

        if not (m := re.search(r'<body[^>]*class="[^"]*postid-(\d+)', html)):
            return
        ref = m.group(1)

        ld = LinkedDataParser.find_linked_data(response, "GardenStore")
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
        item["extras"]["url"] = response.url

        if m := re.search(r'fa-map-marker-alt"></i>\s*([^<]+)</p>', html):
            addr = m.group(1).strip()
            if pc_matches := list(re.finditer(r"\b(\d{5})\b", addr)):
                pc = pc_matches[-1]
                item["street_address"] = addr[: pc.start()].strip()
                item["postcode"] = pc.group(1)
                item["city"] = addr[pc.end() :].strip()

        if m := re.search(r'fa-phone"></i>\s*([^<]+)</p>', html):
            item["phone"] = m.group(1).strip()

        if m := re.search(r'href="([^"]+)"[^>]*btn-site-single|btn-site-single[^>]*href="([^"]+)"', html):
            url = m.group(1) or m.group(2)
            hostname = (urlparse(url).hostname or "").lower().removeprefix("www.")
            if hostname and "." in hostname and hostname not in SOCIAL_DOMAINS:
                item["website"] = url
            elif "linkedin.com" in hostname:
                set_social_media(item, SocialMedia.LINKEDIN, url)

        same_as = ld.get("sameAs", [])
        if not isinstance(same_as, list):
            same_as = [same_as]
        for url in same_as:
            if url and "facebook.com" in url:
                set_social_media(item, SocialMedia.FACEBOOK, url)

        if oh := parse_opening_hours(html):
            item["opening_hours"] = oh

        devices: set[str] = {"computer"}
        for picto in re.findall(r"Pictogramme_([A-Za-z]+)\.png", html, re.IGNORECASE):
            devices.update(PICTOGRAM_TO_DEVICES.get(picto, []))
        tags = Categories.CRAFT_ELECTRONICS_REPAIR.value | {
            "electronics_repair": ";".join(sorted(devices)),
            "computer:repair": "yes",
        }
        if "phone" in devices:
            tags["mobile_phone:repair"] = "yes"
        apply_category(tags, item)

        for lang in set(re.findall(r"flags/([A-Z]{2})\.png", html)) - {"FR"}:
            item["extras"][f"language:{lang.lower()}"] = "yes"

        yield item
