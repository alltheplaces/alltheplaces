import re
from collections.abc import AsyncIterator
from typing import Any, Iterable
from urllib.parse import urlparse

import chompjs
from scrapy.http import Request, Response
from scrapy.spiders import Spider

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_DE, CLOSED_EN, CLOSED_ES, CLOSED_FR, DAYS_EN, OpeningHours
from locations.items import Feature

ALL_CLOSED = CLOSED_EN + CLOSED_FR + CLOSED_DE + CLOSED_ES + ["zatvorené", "zatvorene"]


class EuroreparSpider(Spider):
    name = "eurorepar"
    item_attributes = {"brand": "Eurorepar", "brand_wikidata": "Q117873546"}
    SITES: dict[str, str] = {
        "https://www.eurorepar.fr/nos-garages.html": "FR",
        "https://www.eurorepar.be/garages-demande-de-rendez-vous-et-de-devis.html": "BE",
        "https://www.eurorepar.ch/nos-garages.html": "CH",
        "https://www.eurorepar.at/werkstatten-anforderung-von-terminen.html": "AT",
        "https://www.eurorepar.sk/nos-garages.html": "SK",
        "https://www.eurorepar.dz/nos-garages.html": "DZ",
        "https://www.eurorepar.gp/nos-garages.html": "GP",
        "https://www.eurorepar.mq/nos-garages.html": "MQ",
        "https://www.eurorepar.re/nos-garages.html": "RE",
        "https://www.eurorepar.ma/nos-garages.html": "MA",
        "https://www.eurorepar.com.ar/la-red-eurorepar-car-service.html": "AR",
        "https://www.eurorepar.bg/servizni-centrove.html": "BG",
    }

    async def start(self) -> AsyncIterator[Request]:
        for url, country in self.SITES.items():
            yield Request(url, cb_kwargs={"country": country})

    def parse(self, response: Response, country: str, **kwargs: Any) -> Iterable[Request]:
        for marker in re.findall(r"listMarkers\.push\(\s*(\{.*?\})\s*\)", response.text, re.S):
            garage = chompjs.parse_js_object(marker)
            item = Feature()
            item["ref"] = garage["id"]
            item["branch"] = garage["name"]
            item["street_address"] = garage["address"]
            item["postcode"] = garage["zipcode"]
            item["city"] = garage["city"]
            item["phone"] = garage["tel"]
            item["email"] = garage["email"]
            item["lat"] = float(garage["lat"])
            item["lon"] = float(garage["long"])
            item["country"] = country
            apply_category(Categories.SHOP_CAR_REPAIR, item)
            yield Request(garage["url"], callback=self.parse_detail, cb_kwargs={"item": item})

    def parse_detail(self, response: Response, item: Feature, **kwargs: Any) -> Iterable[Feature]:
        oh = OpeningHours()
        for line in response.css(".garage-detail__hours-panel p::text").getall():
            day_name, _, times = line.partition(":")
            day = OpeningHours.map_day_to_english(day_name)
            if day is None:
                continue
            times = re.sub(r"(\d{1,2})\s*h\s*(\d{2})?", lambda m: f"{m.group(1)}:{m.group(2) or '00'}", times)
            times = re.sub(r"-{2,}", "-", re.sub(r"\s*-\s*", "-", times))
            times = re.sub(r"(?i)fer?m[eé]e?[^0-9]*", " ", times).strip(" -;,:")
            if not times or times.lower() in ALL_CLOSED:
                oh.set_closed(day)
            else:
                oh.add_ranges_from_string(f"{day} {times}", days=DAYS_EN, closed=ALL_CLOSED)
        item["opening_hours"] = oh
        for link in response.css(".garage-detail__tag__travel-container a[href]"):
            href = link.attrib["href"]
            host = urlparse(href).hostname or ""
            is_internal = re.fullmatch(r"(?:[a-z0-9-]+\.)*eurorepar\.[a-z.]+", host) or "contact-garage" in href
            if href.startswith("http") and not is_internal and not any(x in host for x in ("google", "goo.gl")):
                item["website"] = href
                break
        if image := response.css(".splide-garage-gallery .splide__slide img::attr(src)").get():
            name = image.rsplit("/", 1)[-1].lower()
            if "/cache/media/garage/garage_image/" in image and not re.search(r"vignette|g[ée]n[ée]ri", name):
                item["image"] = response.urljoin(image)
        yield item
