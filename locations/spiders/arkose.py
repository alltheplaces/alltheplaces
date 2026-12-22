import json
import re
from typing import Iterable

import scrapy
from scrapy.http import TextResponse

from locations.categories import Categories, Extras, Sport, add_sport, apply_category, apply_yes_no
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser
from locations.structured_data_spider import extract_instagram


class ArkoseSpider(scrapy.Spider):
    name = "arkose"
    start_urls = ["https://arkose.com/ou-grimper"]
    # We fetch locations from a js stored in /lib/, a disallowed path in robots.txt.
    # 3 possible js files to download.
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: TextResponse):
        for src in response.xpath("//script/@src").getall():
            if re.fullmatch(r"https://arkose\.com/lib/s_\w+\.js", src):
                yield scrapy.Request(src, callback=self.parse_map_data)

    def parse_map_data(self, response: TextResponse):
        text = response.text
        blobs = re.findall(r"data\.push\((\{.*?\})\s*\);", text, re.S)
        if add_lofts := re.search(r"addLofts\s*=\s*\[(.*?)\]\s*;", text, re.S):
            blobs += re.findall(r"\{(.*?)\}", add_lofts.group(1), re.S)
        for blob in blobs:
            url = re.search(r"""['"]?url['"]?\s*:\s*['"](https?://[^'"]+)['"]""", blob)
            gps = re.search(r"""['"]?gps['"]?\s*:\s*['"]([^'"]+)['"]""", blob)
            # MRoc lofts listed in arkose website are already covered by climb_up_fr.py spider with more details
            if url and gps and "mroc.fr" not in url.group(1):
                lat, lon = (float(coord) for coord in gps.group(1).split(","))
                yield scrapy.Request(url.group(1), callback=self.parse_salle, cb_kwargs={"lat": lat, "lon": lon})

    def parse_salle(self, response: TextResponse, lat: float, lon: float) -> Iterable[Feature]:
        if "arkose.com" in response.url:
            ld = json.loads(
                response.xpath(
                    '//script[@type="application/ld+json"][contains(., "SportsActivityLocation")]/text()'
                ).get()
            )
            item = LinkedDataParser.parse_ld(ld)
            item["branch"] = item.pop("name").removeprefix("Arkose ")
            item["brand"] = "Arkose"
            item["brand_wikidata"] = "Q124329187"
            item["name"] = "Arkose"
        elif "blockout.fr" in response.url:
            item = Feature()
            item["brand"] = item["name"] = "Block'Out"
            item["branch"] = response.xpath("//h1/text()").get().split(None, 1)[1]
            item["phone"] = response.xpath('//a[contains(@href, "tel:")]/@href').get()
            address = next(
                t
                for t in response.xpath("//ul[contains(@class, 'map-list-contact')]//span/text()").getall()
                if re.search(r"\d{2} ?\d{3}", t)
            )
            street, postcode, city = re.match(r"^(.*?)[,\s]+(\d{2} ?\d{3})\s+(.+)$", address.strip()).groups()
            item["street_address"], item["city"] = street, city
            item["postcode"] = postcode.replace(" ", "")
            oh = OpeningHours()
            segments = []
            for line in response.xpath("//p[contains(., 'Lundi')]//text()").getall():
                if ":" not in line:
                    continue
                days_part, times = line.split(":", 1)
                times = times.strip().replace(" à ", "-").replace("–", "-")
                times = re.sub(r"(\d{1,2})h(\d{2})\b", r"\1:\2", times)
                times = re.sub(r"(\d{1,2})h\b", r"\1:00", times)
                days_part = re.sub(r"week-end( & jours fériés)?", "samedi - dimanche", days_part, flags=re.I)
                segments += [
                    f"{day.strip().replace('–', '-')} {times}"
                    for day in re.split(r",|&|\bet\b", days_part)
                    if day.strip()
                ]
            oh.add_ranges_from_string("; ".join(segments), days=DAYS_FR)
            item["opening_hours"] = oh
        else:
            return
        item["ref"] = response.url
        item["website"] = response.url
        item["lat"] = lat
        item["lon"] = lon
        extract_instagram(item, response)
        if "climatis" in response.text.lower():
            apply_yes_no(Extras.AIR_CONDITIONING, item, True)
        if response.xpath('//a[contains(@href, "/cantine")]'):
            apply_yes_no("food", item, True)
        apply_category(Categories.LEISURE_SPORTS_CENTRE, item)
        add_sport(Sport.CLIMBING, item)
        yield item
