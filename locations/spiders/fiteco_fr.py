import json
import re
from typing import Any, AsyncIterator

import scrapy
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_FR, DAYS_FR, DELIMITERS_FR, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines
from locations.user_agents import BROWSER_DEFAULT

DAYS_FR_PLURAL = DAYS_FR | {
    "lundis": "Mo",
    "mardis": "Tu",
    "mercredis": "We",
    "jeudis": "Th",
    "vendredis": "Fr",
    "samedis": "Sa",
    "dimanches": "Su",
    "Lundis": "Mo",
    "Mardis": "Tu",
    "Mercredis": "We",
    "Jeudis": "Th",
    "Vendredis": "Fr",
    "Samedis": "Sa",
    "Dimanches": "Su",
}
FRENCH_MONTHS = re.compile(
    r"janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre", re.I
)
FRENCH_DAY = re.compile(r"lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche", re.I)


class FitecoFRSpider(scrapy.Spider):
    name = "fiteco_fr"
    item_attributes = {"name": "FITECO"}
    allowed_domains = ["www.fiteco.com"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    async def start(self) -> AsyncIterator[Any]:
        yield scrapy.Request("https://www.fiteco.com/nos-bureaux/", callback=self.parse_map)

    def parse_map(self, response: Response):
        match = re.search(r"loadMapFunctions\('(.*?)'\);", response.text, re.S)
        data = json.loads(match.group(1).replace("\\/", "/").replace('\\"', '"'))
        self.coords = {
            feature["properties"]["id"]: next(iter(feature["geometry"]["coordinates"].values()))
            for feature in data["features"]
        }
        for page in (1, 2):
            yield scrapy.Request(
                f"https://www.fiteco.com/wp-json/wp/v2/bureaux?per_page=100&page={page}&_fields=id,link",
                callback=self.parse_api,
            )

    def parse_api(self, response: Response):
        for bureau in response.json():
            yield scrapy.Request(bureau["link"], callback=self.parse_bureau, meta={"bureau": bureau})

    def parse_bureau(self, response: Response):
        bureau = response.meta["bureau"]
        item = Feature()
        item["ref"] = str(bureau["id"])
        item["website"] = bureau["link"]
        if (latlon := self.coords.get(bureau["id"])) is not None:
            item["lon"], item["lat"] = latlon

        heading = (response.xpath("//h2[1]/text()").get() or "").strip()
        if "FITECO" in heading.upper():
            item["brand"] = "FITECO"
            item["brand_wikidata"] = "Q129970811"
            item["branch"] = re.sub(r"^(Expert-comptable\s+)?FITECO\s+", "", heading, flags=re.I).strip()
        else:
            # Partner firm listed on the Fiteco store finder (e.g. MG Conseils).
            item["name"] = heading

        address_lines = [line.strip() for line in response.css("p.adresse ::text").getall() if line.strip()]
        if address_lines:
            postcode_city = address_lines[-1]
            if postcode_match := re.match(r"^(\d{5})\s+(.*)$", postcode_city):
                item["postcode"] = postcode_match.group(1)
                item["city"] = postcode_match.group(2).strip()
                address_lines = address_lines[:-1]
            if address_lines:
                item["street_address"] = merge_address_lines(address_lines)

        if phone := "".join(response.css("span.phone ::text").getall()).strip():
            item["phone"] = phone
        if email := response.css('span.email a[href^="mailto:"]::attr(href)').get():
            item["email"] = email.removeprefix("mailto:")

        hours_text = " ".join(
            response.xpath(
                '//*[self::h2 or self::h3][contains(., "Horaires d’ouverture")]/following-sibling::*[1]//text()'
            ).getall()
        )
        if opening_hours := self.parse_hours(hours_text):
            item["opening_hours"] = opening_hours

        apply_category(Categories.OFFICE_ACCOUNTANT, item)
        yield item

    def parse_hours(self, hours_text: str) -> OpeningHours:
        oh = OpeningHours()
        hours_text = re.sub(r"(\d)h(\d)", r"\1:\2", hours_text)
        hours_text = re.sub(r"(\d)h(?![\d:])", r"\1:00", hours_text)
        hours_text = hours_text.replace("sans interruption", " ")
        hours_text = re.sub(r"\bet\b", ",", hours_text)
        hours_text = re.sub(r"\bde\s+(?=\d{1,2}:)", "", hours_text)
        hours_text = re.sub(r"\bà\b", "–", hours_text)
        hours_text = re.sub(r"\s*–\s*", "–", hours_text)
        hours_text = re.sub(r"\.{2,}", ".", hours_text)
        hours_text = re.sub(r"\s+", " ", hours_text).strip()
        for segment in re.split(r"(?<=\.)\s+", hours_text):
            if not re.search(r"\d{1,2}:\d{2}", segment) or FRENCH_MONTHS.search(segment):
                continue
            match = re.match(r"^(?P<days>.*?)[\s:]+(?P<times>\d{1,2}:\d{2}.*)$", segment)
            days_part, times = match.group("days").strip(), match.group("times")
            pieces = [
                re.sub(r"^(Les|Le|La|Du|Des)\s+", "", p.strip(), flags=re.I) for p in days_part.split(",") if p.strip()
            ]
            if len(pieces) > 1 and all(FRENCH_DAY.search(p) for p in pieces):
                for piece in pieces:
                    oh.add_ranges_from_string(
                        f"{piece} : {times}", days=DAYS_FR_PLURAL, delimiters=DELIMITERS_FR, closed=CLOSED_FR
                    )
            else:
                oh.add_ranges_from_string(
                    f"{days_part} : {times}", days=DAYS_FR_PLURAL, delimiters=DELIMITERS_FR, closed=CLOSED_FR
                )
        return oh
