import json
import re
from typing import Iterable

from scrapy.http import TextResponse
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

DAY = "(?:" + "|".join(re.escape(d) for d in sorted(DAYS_FR, key=len, reverse=True)) + ")"
TIME_RANGE = r"\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}"


class EntendreFRSpider(SitemapSpider):
    name = "entendre_fr"
    item_attributes = {"brand": "Entendre", "brand_wikidata": "Q132101015"}
    sitemap_urls = ["https://www.entendre.com/robots.txt"]
    sitemap_rules = [(r"/trouver_centre/centre-", "parse")]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        item = Feature()
        item["ref"] = response.url.rstrip("/").rsplit("/", 1)[-1]
        branch = response.css("h1 span.link::text").get()
        if branch:
            item["branch"] = branch.capitalize()
        item["website"] = response.url
        item["phone"] = response.css("a.tel-centre::attr(href)").get()
        item["email"] = response.css("a.email-centre::attr(href)").get()

        data_map = response.css("div.fiche-centre__map::attr(data-map)").get()
        if data_map:
            item["lat"] = json.loads(data_map)["lat"]
            item["lon"] = json.loads(data_map)["lng"]

        lines = [t.strip() for t in response.css("p.black-bold-text::text").getall() if t.strip()]
        if lines:
            postcode_city = re.match(r"^(\d{4,5})\s+(.+)$", lines[-1])
            if postcode_city:
                item["postcode"] = postcode_city.group(1)
                item["city"] = postcode_city.group(2)
                if len(postcode_city.group(1)) == 4:
                    item["country"] = "CH"
                    if item["phone"]:
                        item["phone"] = "tel:+41" + item["phone"].removeprefix("tel:")
                lines = lines[:-1]
            if lines:
                item["street_address"] = merge_address_lines(lines)

        hours_text = " ".join(response.css("#centreHoraire .accordion-body ::text").getall()).strip()
        if hours_text:
            item["opening_hours"] = self.parse_hours(hours_text)

        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item

    def parse_hours(self, text: str) -> OpeningHours:
        oh = OpeningHours()
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if not re.search(r"\d{1,2}h\d{2}", sentence) or "Semaine" in sentence:
                continue
            if not re.search(rf"(?:Le |Du )?{DAY}\b", sentence, re.I):
                continue
            sentence = re.sub(r"(\d)h(\d)", r"\1:\2", sentence)
            sentence = re.sub(r"(\d)h\b", r"\1:00", sentence)
            sentence = sentence.replace(" et de ", ", ")
            sentence = re.sub(r"\bde\b", " ", sentence)
            sentence = re.sub(r"\bDu\b", "", sentence, flags=re.I)
            sentence = re.sub(r"\bau\b", "-", sentence, flags=re.I)
            sentence = re.sub(r"\bà\b", "-", sentence)
            sentence = re.sub(r"\bsur rendez-vous\b", "", sentence, flags=re.I)
            sentence = re.sub(r"\s+", " ", sentence).strip()
            for match in re.finditer(
                rf"(?:Le )?((?:{DAY})(?:\s*-\s*{DAY})?(?:\s*,\s*{DAY})*)\s*:?\s*((?:{TIME_RANGE})(?:\s*,\s*{TIME_RANGE})*)",
                sentence,
                re.I,
            ):
                days = self.parse_days(match.group(1))
                for time_range in match.group(2).split(","):
                    start, end = re.split(r"\s*-\s*", time_range.strip())
                    oh.add_days_range(days, start, end)
        return oh

    def parse_days(self, text: str) -> list[str]:
        days = []
        for part in text.split(","):
            part = part.strip()
            day_range = re.match(rf"^({DAY})\s*-\s*({DAY})$", part, re.I)
            if day_range:
                first = self.day_code(day_range.group(1))
                last = self.day_code(day_range.group(2))
                i, j = DAYS.index(first), DAYS.index(last)
                days.extend(DAYS[i : j + 1] if i <= j else DAYS[i:] + DAYS[: j + 1])
            else:
                days.append(self.day_code(part))
        return days

    def day_code(self, day: str) -> str:
        return next(v for k, v in DAYS_FR.items() if k.lower() == day.lower())
