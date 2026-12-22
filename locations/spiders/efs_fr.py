import json
import re

from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

TIME_RANGE_RE = re.compile(r"\d{1,2}:\d{2}\s*(?:à|au|[-\u2013\u2014])\s*\d{1,2}:\d{2}")
DAY_RE = re.compile(r"\b(lundi|lun|mardi|mar|mercredi|mer|jeudi|jeu|vendredi|ven|samedi|sam|dimanche|dim)\b", re.I)
# Lines with conditional or one-off hours (nth weekday of month, alternate weeks, exceptional closures) are not regular opening hours
CONDITIONAL_RE = re.compile(
    r"du mois|/mois|semaine|un samedi sur|sur deux|sur rdv|fois par mois|exceptionnel|\b\d{1,2}(?:er|ème|e)?\s+(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\b",
    re.I,
)
DAY_PAREN_RE = re.compile(
    r"\b(?:lundi|lun|mardi|mar|mercredi|mer|jeudi|jeu|vendredi|ven|samedi|sam|dimanche|dim)\w*\s*\([^)]*(?:semaine|fois|du mois|sur deux|paires|impaires)[^)]*\)",
    re.I,
)


class EfsFRSpider(SitemapSpider):
    name = "efs_fr"
    item_attributes = {"brand": "EFS", "brand_wikidata": "Q3591543"}
    sitemap_urls = ["https://dondesang.efs.sante.fr/sitemap.xml"]
    sitemap_rules = [(r"/(?!articles/)[a-z-]+/maison-du-don", "parse")]

    def sitemap_filter(self, entries):
        for entry in entries:
            entry["loc"] = entry["loc"].replace("http://", "https://")
            yield entry

    def parse(self, response: Response):
        data = json.loads(response.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()').get())["data"]
        item = Feature()
        item["ref"] = str(data["id"])
        item["name"] = response.css("div.element-nearest-points div.address::text").get() or data["name"]
        item["lat"] = data["latitude"]
        item["lon"] = data["longitude"]
        item["postcode"] = data["postCode"]
        city = data["city"].split(" ", 1)
        item["city"] = city[1] if len(city) == 2 else city[0]
        street_parts = [
            p for p in (data["address1"], data["address2"]) if p and not p.lower().startswith("maison du don")
        ]
        item["street_address"] = merge_address_lines(street_parts)
        phone = data["phone"]
        if phone and phone.replace(" ", "").startswith("0800"):
            phone = None
        item["phone"] = phone
        item["website"] = response.url
        item["country"] = {"guadeloupe-guyane": "GP", "la-reunion-ocean-indien": "RE"}.get(
            response.url.split("/")[3], "FR"
        )
        apply_category(Categories.BLOOD_DONATION, item)
        item["extras"]["blood:plasma"] = "yes" if data["givePlasma"] else "no"
        item["extras"]["blood:platelets"] = "yes" if data["givePlatelet"] else "no"
        if data["horaires"]:
            hours_text = re.sub(r"<br\s*/?>", "\n", data["horaires"])
            hours_text = re.sub(r"<[^>]+>", " ", hours_text)
            hours_text = re.sub(r"(\d)[^\S\n]*h[^\S\n]*(\d)", r"\1:\2", hours_text)
            hours_text = re.sub(r"(\d)[^\S\n]*h(?![\d])", r"\1:00", hours_text)
            oh = OpeningHours()
            for line in hours_text.split("\n"):
                line = DAY_PAREN_RE.sub(" ", line)
                if CONDITIONAL_RE.search(line):
                    continue
                line = re.sub(r"\([^)]*\)", " ", line)
                line = re.sub(r"\b(le|la|les|du|des|un|une)\s+", "", line, flags=re.I).strip(" :-")
                ranges = TIME_RANGE_RE.findall(line)
                if not ranges:
                    continue
                day_part = line[: TIME_RANGE_RE.search(line).start()].strip(" :-")
                if not day_part:
                    continue
                for time_range in ranges:
                    if re.search(r"\bau\b", day_part, re.I):
                        try:
                            oh.add_ranges_from_string(
                                f"{day_part} {time_range}", days=DAYS_FR, delimiters=DELIMITERS_FR, closed=CLOSED_FR
                            )
                        except Exception:
                            pass
                    else:
                        for day in DAY_RE.findall(day_part):
                            try:
                                oh.add_ranges_from_string(
                                    f"{day} {time_range}", days=DAYS_FR, delimiters=DELIMITERS_FR, closed=CLOSED_FR
                                )
                            except Exception:
                                pass
            if oh.day_hours:
                item["opening_hours"] = oh
        yield item
