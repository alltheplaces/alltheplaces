import re

import scrapy

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT

# Countries where the site has a local version in a language other than English.
LANGUAGES = {
    "AT": "de",
    "BR": "pt",
    "DE": "de",
    "ES": "es",
    "FR": "fr",
    "IT": "it",
    "JP": "ja",
    "KR": "ko",
    "LU": "fr",
    "MC": "fr",
    "MX": "es",
}


class BottegaVenetaSpider(PlaywrightSpider):
    name = "bottega_veneta"
    item_attributes = {"brand": "Bottega Veneta", "brand_wikidata": "Q894874"}
    allowed_domains = ["bottegaveneta.com"]
    start_urls = ["https://www.bottegaveneta.com/de-de/storelocator"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {"ROBOTSTXT_OBEY": False, "USER_AGENT": BROWSER_DEFAULT}

    def parse(self, response):
        self.locales = set(re.findall(r"bottegaveneta\.com/([a-z]{2}-[a-z]{2})[/\"]", response.text))
        countries = response.xpath('//select[@id="country"]/option/@value').getall()
        for country in countries:
            url = f"https://www.bottegaveneta.com/on/demandware.store/Sites-BV-R-WEUR-Site/de_DE/Stores-FindStoresData?countryCode={country}"
            yield scrapy.Request(url=url, callback=self.store_parse, cb_kwargs={"country": country})

    def store_parse(self, response, country):
        for store in response.json()["storesData"]["stores"]:
            item = DictParser.parse(store)
            item["website"] = self.localize_website(store.get("detailsUrl"), country)
            item["branch"] = item.pop("name")
            oh = OpeningHours()
            for day, hour in store.get("openingHours").items():
                if hour.get("openFromTo") == "NO DATA":
                    continue
                oh.add_range(day, hour.get("openFromTo").split(" - ")[0], hour.get("openFromTo").split(" - ")[1])
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_FASHION_ACCESSORIES, item)
            yield item

    def localize_website(self, url: str | None, country: str) -> str | None:
        # The store list comes from the German site, so every detailsUrl starts with /de-de/.
        if not url:
            return url
        language = LANGUAGES.get(country, "en")
        country = country.lower()
        for locale in (f"{language}-{country}", f"en-{country}", "en-en"):
            if locale in self.locales:
                return url.replace("/de-de/", f"/{locale}/", 1)
        return url
