import json
import re

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature


class LejobadequatFRSpider(Spider):
    name = "lejobadequat_fr"
    item_attributes = {"brand": "Adéquat", "brand_wikidata": "Q126916756"}
    allowed_domains = ["www.lejobadequat.com"]

    async def start(self):
        yield Request("https://www.lejobadequat.com/nos-agences", callback=self.parse_listing)

    def parse_listing(self, response: Response):
        fwp_json = response.xpath("//script[contains(., 'FWP_JSON')]/text()").re_first(r"FWP_JSON = (\{.*\});")
        locations = json.loads(fwp_json)["preload_data"]["settings"]["map"]["locations"]
        self.coords = {str(loc["post_id"]): loc["position"] for loc in locations}
        yield Request("https://www.lejobadequat.com/agence-sitemap.xml", callback=self.parse_sitemap)

    def parse_sitemap(self, response: Response):
        for url in response.xpath("//*[local-name()='loc']/text()").getall():
            # Skip "Inside Staffing"/"Hub" pages: Adéquat offices hosted on client sites (partners), not own agencies
            if "/nos-agences/" in url and "inside-staffing" not in url and "adequat-hub" not in url:
                yield Request(url, callback=self.parse_agence)

    def parse_agence(self, response: Response):
        item = Feature()
        item["ref"] = response.xpath("//body[contains(@class, 'postid-')]/@class").re_first(r"postid-(\d+)")
        position = self.coords.get(item["ref"], {})
        item["lat"] = position.get("lat")
        item["lon"] = position.get("lng")
        item["website"] = response.url
        item["branch"] = re.sub(
            r"^Adéquat Intérim & Recrutement\s+",
            "",
            response.css(".encart_title_adresse h1::text").get("").strip(),
            flags=re.IGNORECASE,
        )

        address = " ".join(response.css(".adresse_agence ::text").getall()).replace("\xa0", " ")
        address = re.sub(r"\s+", " ", address).strip()
        if m := re.match(r"(.+),\s*(\d{5})\s+(.+)$", address):
            item["street_address"] = m.group(1).strip()
            item["postcode"] = m.group(2)
            item["city"] = m.group(3).strip()
        else:
            item["addr_full"] = address

        item["phone"] = response.css('a[href^="tel:"]::attr(href)').get()

        if place_id := response.xpath('//a[contains(@href, "maps/dir/")]/@href').re_first(
            r"destination_place_id=([^&]+)"
        ):
            item["extras"]["ref:google:place_id"] = place_id

        oh = OpeningHours()
        has_open_range = False
        for row in response.css(".agenceDetail_horaires:not(.hide_desktop) table tr"):
            day = DAYS_FR.get(row.css("td:first-child::text").get("").strip())
            if not day:
                continue
            times = " ".join(row.css("td:nth-child(2) ::text").getall())
            if "ferm" in times.lower():
                oh.set_closed(day)
                continue
            for start, end in re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", times):
                oh.add_range(day, start, end)
                has_open_range = True
        if has_open_range:
            item["opening_hours"] = oh

        apply_category(Categories.OFFICE_EMPLOYMENT_AGENCY, item)
        yield item
