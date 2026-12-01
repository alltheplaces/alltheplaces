from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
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


class SaintLaurentSpider(JSONBlobSpider, PlaywrightSpider):
    name = "saint_laurent"
    item_attributes = {"brand": "Saint Laurent", "brand_wikidata": "Q2282172"}
    allowed_domains = ["ysl.com"]
    start_urls = [f"https://www.ysl.com/api/v1/ysl/stores?locale=en-us&countryCode={country}" for country in COUNTRIES]
    locations_key = "items"
    name_is_branch = True
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "ROBOTSTXT_OBEY": False,
        "USER_AGENT": BROWSER_DEFAULT,
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 180 * 1000,
    }

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = response.urljoin(feature["permalinkUrl"])
        item["opening_hours"] = OpeningHours()
        for day, hours in feature["openingHours"].items():
            if hours == "appointment.store-status-closed":
                item["opening_hours"].set_closed(day)
            else:
                open_time, close_time = hours.split(" - ")
                item["opening_hours"].add_range(day, open_time, close_time, time_format="%I:%M %p")
        apply_category(Categories.SHOP_CLOTHES, item)
        yield item
