import json
import re

from parsel import Selector
from scrapy import Request, Spider

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature

OVERSEAS_POSTCODE_PREFIXES = {
    "971": "GP",
    "972": "MQ",
    "973": "GF",
    "974": "RE",
    "976": "YT",
}

LANGUAGES_FR = {
    "Allemand": "de",
    "Anglais": "en",
    "Arabe": "ar",
    "Espagnol": "es",
    "Français": "fr",
    "Italien": "it",
}


class NotairesFRSpider(Spider):
    name = "notaires_fr"
    requires_proxy = True  # Incapsula blocks direct requests via TLS fingerprinting.
    start_urls = ["https://www.notaires.fr/fr/directory"]

    def parse(self, response):
        drupal_settings = json.loads(
            response.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()').get()
        )
        for feature in drupal_settings["leaflet"]["csn_professional_directory_map"]["features"]:
            node_id = re.search(r"/node/(\d+)/", feature["popup"]["value"]).group(1)
            yield Request(
                f"https://www.notaires.fr/fr/leaflet-ajax-popup/node/{node_id}/full/und",
                callback=self.parse_office,
                cb_kwargs={
                    "ref": node_id,
                    "name": feature["title"],
                    "lat": feature["lat"],
                    "lon": feature["lon"],
                },
            )

    def parse_office(self, response, ref, name, lat, lon):
        # Drupal sometimes wraps AJAX JSON in <textarea> for non-XHR requests.
        text = response.text.strip()
        if text.startswith("<textarea>"):
            text = text.removeprefix("<textarea>").removesuffix("</textarea>")
        commands = json.loads(text)
        html = "".join(cmd["data"] for cmd in commands if cmd.get("command") == "insert")
        sel = Selector(text=html)

        postcode = sel.css(".postal-code::text").get()
        country = OVERSEAS_POSTCODE_PREFIXES.get(postcode[:3], "FR") if postcode else "FR"

        oh = OpeningHours()
        for row in sel.css(".office-hours__item"):
            day_label = row.css(".office-hours__item-label::text").get()
            slots = row.css(".office-hours__item-slots::text").get()
            day = DAYS_FR.get(day_label.strip()) if day_label else None
            slots = slots.strip() if slots else None
            if not day or not slots:
                continue
            if slots.lower() in ("fermé", "fermée", "ferme", "fermee"):
                oh.set_closed(day)
                continue
            for slot in slots.split("/"):
                if m := re.match(r"(\d{2}:\d{2})-(\d{2}:\d{2})", slot.strip()):
                    oh.add_range(day, m.group(1), m.group(2))

        item = Feature(
            ref=ref,
            name=name,
            lat=lat,
            lon=lon,
            street_address=sel.css(".address-line1::text").get(),
            postcode=postcode,
            city=sel.css(".locality::text").get(),
            country=country,
            phone=sel.css(".field--telephone a::text").get(),
            website=sel.css(".field--link a::attr(href)").get(),
            email=sel.css('.field--email a[href^="mailto:"]::attr(href)').get(),
        )
        if oh.day_hours or oh.days_closed:
            item["opening_hours"] = oh
        if languages := sel.css(".field-spoken-languages::text").get():
            item["extras"]["languages"] = ";".join(LANGUAGES_FR[lang.strip()] for lang in languages.split(","))
        apply_category(Categories.OFFICE_NOTARY, item)
        yield item
