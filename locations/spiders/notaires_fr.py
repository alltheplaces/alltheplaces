import json
import re
from collections.abc import AsyncIterator, Iterator
from typing import Any

from parsel import Selector
from playwright.async_api import Error as PlaywrightError
from scrapy import Request
from scrapy.http import Response
from scrapy_playwright.page import PageMethod

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS

LANGUAGES_FR = {
    "Allemand": "de",
    "Anglais": "en",
    "Arabe": "ar",
    "Espagnol": "es",
    "Français": "fr",
    "Italien": "it",
    "Portugais": "pt",
}

BATCH_SIZE = 20


async def wait_for_incapsula(page) -> None:
    await page.wait_for_selector('script[data-drupal-selector="drupal-settings-json"]', state="attached", timeout=60000)
    await page.wait_for_timeout(2000)


class NotairesFRSpider(PlaywrightSpider):
    name = "notaires_fr"
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        # "fetch" is required for page.evaluate(fetch(...)) calls that retrieve
        # AJAX office data from inside the browser (carrying Incapsula cookies).
        "PLAYWRIGHT_ABORT_REQUEST": lambda request: request.resource_type
        not in [
            "document",
            "script",
            "xhr",
            "fetch",
            "image",
        ],
    }

    async def start(self) -> AsyncIterator[Any]:
        yield Request(
            "https://www.notaires.fr/fr/directory",
            callback=self.parse,
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [PageMethod(wait_for_incapsula)],
            },
        )

    async def parse(self, response: Response) -> AsyncIterator[Any]:
        page = response.meta["playwright_page"]
        try:
            drupal_settings = json.loads(
                response.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()').get()
            )
            features = drupal_settings["leaflet"]["csn_professional_directory_map"]["features"]

            offices = []
            for feature in features:
                node_id = re.search(r"/node/(\d+)/", feature["popup"]["value"]).group(1)
                offices.append(
                    {
                        "ref": node_id,
                        "name": feature["title"],
                        "lat": feature["lat"],
                        "lon": feature["lon"],
                        "url": f"https://www.notaires.fr/fr/leaflet-ajax-popup/node/{node_id}/full/und",
                    }
                )

            for i in range(0, len(offices), BATCH_SIZE):
                batch = offices[i : i + BATCH_SIZE]
                urls = [o["url"] for o in batch]
                try:
                    bodies = await page.evaluate(
                        "(urls) => Promise.all(urls.map((u) => fetch(u).then((r) => r.text())))", urls
                    )
                except PlaywrightError:
                    # CI timeout closed the browser mid-crawl; stop cleanly.
                    break
                for office, body in zip(batch, bodies):
                    try:
                        for item in self.parse_office(body, **office):
                            yield item
                    except json.JSONDecodeError:
                        # Incapsula rate-limited this request; skip and continue.
                        continue
                try:
                    await page.wait_for_timeout(1000)
                except PlaywrightError:
                    break
        finally:
            try:
                await page.close()
            except PlaywrightError:
                pass

    def parse_office(self, text: str, ref, name, lat, lon, url) -> Iterator[Any]:
        text = text.strip()
        if text.startswith("<textarea>"):
            text = text.removeprefix("<textarea>").removesuffix("</textarea>")
        commands = json.loads(text)
        html = "".join(cmd["data"] for cmd in commands if cmd.get("command") == "insert")
        sel = Selector(text=html)

        postcode = sel.css(".postal-code::text").get()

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
            phone=sel.css(".field--telephone a::text").get(),
            website=sel.css(".field--link a::attr(href)").get(),
            email=sel.css('.field--email a[href^="mailto:"]::attr(href)').get(),
        )
        if oh.day_hours or oh.days_closed:
            item["opening_hours"] = oh
        if languages := sel.css(".field-spoken-languages::text").get():
            codes = [LANGUAGES_FR.get(lang.strip()) for lang in languages.split(",")]
            codes = [c for c in codes if c]
            if codes and codes != ["fr"]:
                item["extras"]["languages"] = ";".join(codes)
        apply_category(Categories.OFFICE_NOTARY, item)
        yield item
