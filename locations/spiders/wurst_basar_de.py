import json
import re
from html import unescape

from scrapy import Request, Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours, sanitise_day
from locations.items import Feature


class WurstBasarDESpider(Spider):
    name = "wurst_basar_de"
    item_attributes = {"brand": "Wurst-Basar", "brand_wikidata": "Q142342395"}
    allowed_domains = ["wurst-basar.de"]
    start_urls = ["https://wurst-basar.de/filialfinder/"]

    def parse(self, response):
        # The store finder embeds the coordinates of most stores in a JS blob;
        # two stores are missing from it and are yielded without coordinates.
        map_data = json.loads(re.search(r"var map_data = (\{.*?\});", response.text, re.DOTALL).group(1))
        self.coords = {location["link"]: (location["lat"], location["lng"]) for location in map_data["locations"]}
        yield Request(
            "https://wurst-basar.de/wp-json/wp/v2/filiale?per_page=100",
            callback=self.parse_list,
        )

    def parse_list(self, response):
        posts = response.json()
        titles = {post["slug"]: " ".join(unescape(post["title"]["rendered"]).split()) for post in posts}
        for post in posts:
            # WordPress published the Barsinghausen Kaufland store twice; the
            # copy's slug is the original slug plus a numeric suffix.
            if match := re.match(r"(.*)-\d+$", post["slug"]):
                if match.group(1) in titles and titles[match.group(1)] == titles[post["slug"]]:
                    continue
            yield Request(
                post["link"],
                callback=self.parse_store,
                meta={"ref": str(post["id"]), "branch": titles[post["slug"]]},
            )

    def parse_store(self, response):
        item = Feature()
        item["ref"] = response.meta["ref"]
        item["branch"] = response.meta["branch"]
        item["website"] = response.url
        if coords := self.coords.get(response.url):
            item["lat"], item["lon"] = coords

        lines = response.xpath('//h2[normalize-space()="Anschrift"]/following-sibling::p[1]//text()').getall()
        address = ", ".join(line.strip().rstrip(",") for line in lines if line.strip())
        if match := re.match(r"(.*),?\s+(\d{5})\s+(.+)$", address):
            item["street_address"] = match.group(1)
            item["postcode"] = match.group(2)
            item["city"] = match.group(3)

        item["phone"] = "".join(
            response.xpath('//h2[normalize-space()="Kontakt"]/following-sibling::p[1]//text()').getall()
        ).strip()

        opening_hours = OpeningHours()
        for line in response.xpath(
            '(//ul[contains(concat(" ", normalize-space(@class), " "), " filiale-hours ")])[1]//li/text()'
        ).getall():
            day, _, times = line.partition(":")
            start, _, end = times.partition("–")
            opening_hours.add_range(
                sanitise_day(day.strip(), DAYS_DE), start.strip().replace(".", ":"), end.strip().replace(".", ":")
            )
        item["opening_hours"] = opening_hours

        apply_category(Categories.SHOP_BUTCHER, item)
        yield item
