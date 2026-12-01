from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT

COUNTRIES = [
    "AU",
    "AT",
    "BH",
    "BE",
    "BR",
    "CA",
    "CN",
    "CZ",
    "DK",
    "DO",
    "FR",
    "DE",
    "GR",
    "HK",
    "IN",
    "ID",
    "IE",
    "IT",
    "JP",
    "KZ",
    "KW",
    "MO",
    "MY",
    "MX",
    "MC",
    "MA",
    "NL",
    "NZ",
    "NO",
    "PA",
    "PH",
    "PL",
    "PT",
    "QA",
    "KR",
    "SA",
    "SG",
    "ES",
    "SE",
    "CH",
    "TW",
    "TH",
    "TR",
    "UA",
    "AE",
    "GB",
    "US",
    "VN",
]


class SaintLaurentSpider(PlaywrightSpider):
    name = "saint_laurent"
    item_attributes = {"brand": "Saint Laurent", "brand_wikidata": "Q2282172"}
    allowed_domains = ["ysl.com"]
    start_urls = [f"https://www.ysl.com/api/v1/ysl/stores?locale=en-us&countryCode={country}" for country in COUNTRIES]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 180 * 1000,
    }

    def parse(self, response):
        for store in response.json()["items"]:
            item = DictParser.parse(store)
            item["website"] = response.urljoin(store["permalinkUrl"])
            item["branch"] = item.pop("name")
            oh = OpeningHours()
            for day, hours in store["openingHours"].items():
                if hours == "appointment.store-status-closed":
                    oh.set_closed(day)
                else:
                    oh.add_range(day, hours.split(" - ")[0], hours.split(" - ")[1], time_format="%I:%M %p")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
