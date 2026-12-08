import json
import re
from urllib.parse import parse_qs, urlparse

from scrapy import FormRequest, Selector, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import CLOSED_EN, CLOSED_ES, DAYS_EN, DAYS_ES, DELIMITERS_ES, NAMED_DAY_RANGES_EN, OpeningHours
from locations.items import Feature

# Authorised dealers trading under their own name, and boutiques of other
# brands (Rolex, Tudor) operated by Tous, are not Tous stores.
EXCLUDED_NAMES = ("rolex", "tudor", "reeds jewelers", "miami lakes jewelers", "gioielleria vallese", "sezam")


class TousSpider(Spider):
    name = "tous"
    item_attributes = {"brand": "Tous", "brand_wikidata": "Q3815128"}
    # The store locator links every non-EU store's detail page through
    # /on/demandware.store/, which the site's robots.txt blanket-disallows
    # as an "internal technical endpoint"; those pages are the public store
    # pages, so the spider cannot obey robots.txt and still reach them.
    custom_settings = {"ROBOTSTXT_OBEY": False}
    start_urls = [
        "https://www.tous.com/cl-es/stores",
        "https://www.tous.com/co-es/stores",
        "https://www.tous.com/cr-es/stores",
        "https://www.tous.com/cz-cs/stores",
        "https://www.tous.com/de-de/stores",
        "https://www.tous.com/es-es/stores",
        "https://www.tous.com/fr-fr/stores",
        "https://www.tous.com/gr-el/stores",
        "https://www.tous.com/il-iw/stores",
        "https://www.tous.com/it-it/stores",
        "https://www.tous.com/mx-es/stores",
        "https://www.tous.com/pe-es/stores",
        "https://www.tous.com/pl-pl/stores",
        "https://www.tous.com/pr-en/stores",
        "https://www.tous.com/pt-pt/stores",
        "https://www.tous.com/sa-en/stores",
        "https://www.tous.com/sk-sk/stores",
        "https://www.tous.com/us-en/stores",
    ]

    def parse(self, response: TextResponse, **kwargs):
        yield from self.parse_locations(response, response.css("[data-locations]::attr(data-locations)").get())
        # Countries without their own market site are only reachable through the store finder API.
        if response.url == "https://www.tous.com/es-es/stores":
            markets = {url.split("/")[3].split("-")[0].upper() for url in self.start_urls}
            for country in response.xpath('//select[@id="store-locator-form-country"]/option/@value').getall():
                if country not in markets:
                    yield FormRequest(
                        "https://www.tous.com/on/demandware.store/Sites-tous_eu-Site/es_ES/Stores-FindAPIStores",
                        formdata={"countryCode": country, "haveStores": "true"},
                        callback=self.parse_country,
                        cb_kwargs={"country": country},
                    )

    def parse_country(self, response: TextResponse, country: str):
        yield from self.parse_locations(response, response.json()["locations"], country)

    def parse_locations(self, response: TextResponse, locations: str, country: str | None = None):
        for location in json.loads(locations):
            if any(excluded in location["name"].lower() for excluded in EXCLUDED_NAMES):
                continue
            info = Selector(text=location["infoWindowHtml"])
            detail_url = info.css("a::attr(href)").get()
            item = Feature()
            item["ref"] = parse_qs(urlparse(detail_url).query)["storeId"][0]
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            if country:
                item["country"] = country
            branch = re.sub(r"^\d+\s+", "", location["name"].strip())
            for prefix in ("TOUS ", "CASA TOUS ", "CASATOUS "):
                branch = branch.removeprefix(prefix)
            item["branch"] = branch
            yield response.follow(
                detail_url,
                callback=self.parse_store,
                cb_kwargs={"item": item, "fallback": [p.xpath("string(.)").get("").strip() for p in info.css("p")]},
            )

    def parse_store(self, response: TextResponse, item: Feature, fallback: list):
        item["website"] = response.url
        if email := response.css('a[href^="mailto:"]::attr(href)').get():
            item["email"] = email.split(";")[0]
        if phone := response.css('a[href^="tel:"]::attr(href)').get():
            item["phone"] = phone
        elif len(fallback) > 2 and fallback[2]:
            item["phone"] = fallback[2]
        address = response.css("address.store-address").xpath("string(.)").get("").strip()
        if not address and len(fallback) > 1:
            address = fallback[1]
        parts = [part.strip() for part in address.split(",")]
        if re.fullmatch(r"[A-Z]{2}", parts[-1]):
            # es-es pages end every address in "ES", whatever the store's country.
            item.setdefault("country", parts.pop())
            item["city"] = parts.pop()
            if parts and (match := re.fullmatch(r"([A-Z]{2}) (\d{5}(?:-\d{4})?)", parts[-1])):
                item["state"] = match.group(1)
                item["postcode"] = match.group(2)
                parts.pop()
            elif parts and re.fullmatch(r"\d{2,7}(-\d{3,4})?", parts[-1]):
                item["postcode"] = parts.pop()
        item["addr_full"] = ", ".join(parts)
        for text in response.css(".store-details-page-store-info-text-container-text::text").getall():
            if re.search(r"\d{1,2}:\d{2}", text):
                oh = OpeningHours()
                oh.add_ranges_from_string(
                    text.strip(),
                    days=DAYS_EN | DAYS_ES,
                    delimiters=DELIMITERS_ES,
                    closed=CLOSED_EN + CLOSED_ES,
                    named_day_ranges=NAMED_DAY_RANGES_EN,
                )
                if oh.as_opening_hours():
                    item["opening_hours"] = oh
                break
        apply_category(Categories.SHOP_JEWELRY, item)
        yield item
