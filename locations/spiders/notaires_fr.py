import json
import re
from collections.abc import AsyncIterator, Iterator
from typing import Any

from babel import Locale
from parsel import Selector
from scrapy import Request
from scrapy.http import Response
from scrapy_playwright.page import PageMethod

from locations.categories import Categories, apply_category, apply_yes_no
from locations.hours import CLOSED_FR, DAYS_FR, OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS

LANGUAGE_CODES = {name.lower(): code for code, name in Locale("fr").languages.items()}
FETCH = "url => fetch(url, {headers: {'X-Requested-With': 'XMLHttpRequest'}}).then(response => response.text())"


async def wait_for_incapsula(page) -> None:
    await page.wait_for_selector('script[data-drupal-selector="drupal-settings-json"]', state="attached", timeout=60000)
    await page.wait_for_timeout(2000)


class NotairesFRSpider(PlaywrightSpider):
    name = "notaires_fr"
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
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

    def parse(self, response: Response) -> Iterator[Any]:
        self.page = response.meta["playwright_page"]
        drupal_settings = json.loads(
            response.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()').get()
        )
        for feature in drupal_settings["leaflet"]["csn_professional_directory_map"]["features"]:
            node_id = re.search(r"/node/(\d+)/", feature["popup"]["value"]).group(1)
            # Navigating to the popup URL is unreliable behind Incapsula, so fetch() it from the cleared page.
            # The data: URL only queues the fetch, and deduplicates repeated map features.
            yield Request(
                f"data:,{node_id}",
                callback=self.parse_office,
                cb_kwargs={
                    "ref": node_id,
                    "name": feature["title"],
                    "lat": feature["lat"],
                    "lon": feature["lon"],
                },
            )

    async def parse_office(self, response: Response, ref: str, name: str, lat: float, lon: float) -> AsyncIterator[Any]:
        url = f"https://www.notaires.fr/fr/leaflet-ajax-popup/node/{ref}/full/und"
        text = (await self.page.evaluate(FETCH, url)).strip()
        text = text.removeprefix("<textarea>").removesuffix("</textarea>")
        if not text.startswith("["):
            raise ValueError(f"Expected JSON from {url}, got: {text[:500]}")
        html = "".join(cmd["data"] for cmd in json.loads(text) if cmd.get("command") == "insert")
        sel = Selector(text=html)

        postcode = sel.css(".postal-code::text").get()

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
        item["extras"]["@source_uri"] = url
        item["opening_hours"] = OpeningHours()
        for row in sel.css(".office-hours__item"):
            item["opening_hours"].add_ranges_from_string(
                " ".join(row.css("::text").getall()), days=DAYS_FR, closed=CLOSED_FR
            )
        if languages := sel.css(".field-spoken-languages::text").get():
            for language in languages.split(","):
                if code := LANGUAGE_CODES.get(language.strip().lower()):
                    apply_yes_no(f"language:{code}", item, True)
        apply_category(Categories.OFFICE_NOTARY, item)
        yield item
