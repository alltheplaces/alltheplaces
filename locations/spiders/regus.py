from typing import Any, AsyncIterator

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Drink, Extras, apply_category, apply_yes_no
from locations.country_utils import get_locale
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import FIREFOX_LATEST

# Opening hours are not displayed anywhere on the public site.
# They are available per-location from the API at
# https://www.regus.com/api/v3/openinghours?culture=en&centerNumber=<id>
# but were intentionally not scraped (staffed hours only, not access hours).

# IWG brands with verified NSI entries
BRAND_WIKIDATA = {
    "Regus": "Q130240418",
    "Spaces": "Q87629680",
}

REGUS_SUPPORTED_LANGS = {"en", "fr", "de", "es", "pt", "it", "nl", "ja", "zh", "ko", "ru", "pl", "tr", "ar"}

# Amenities from search-geo-locations mappable to OSM tags via apply_yes_no
AMENITY_TAGS = {
    "WheelchairAccessible": Extras.WHEELCHAIR,
    "OnsiteParking": Extras.PARKING,
    "CafeAndBaristaCoffee": Drink.COFFEE,
    "OnsiteRestaurant": "restaurant",
    "GymAndFitnessRoom": "gym",
    "Showers": Extras.SHOWERS,
    "OutdoorTerrace": Extras.OUTDOOR_SEATING,
}


class RegusSpider(PlaywrightSpider):
    name = "regus"
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "ROBOTSTXT_OBEY": False,
        "COOKIES_ENABLED": False,
        "USER_AGENT": FIREFOX_LATEST,
    }

    async def start(self) -> AsyncIterator[Any]:
        yield Request(
            url="https://www.regus.com/api/v3/search-geo-locations?lang=en&lat=50&lng=10&take=20000&skip=0&radius=20000",
            callback=self.parse,
        )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["geoResults"]:
            item = Feature()
            item["ref"] = str(location["id"])
            item["lat"] = location["latitude"]
            item["lon"] = location["longitude"]
            item["branch"] = location["name"]
            item["country"] = location["countryIso2Code"]

            address = location["address"]
            parts = address.rsplit(", ", 1)
            if len(parts) == 2 and len(parts[1]) == 3 and parts[1].isalpha():
                item["addr_full"] = parts[0]
            else:
                item["addr_full"] = address

            link_parts = location["link"].split("/")
            if len(link_parts) >= 4:
                locale = get_locale(location["countryIso2Code"])
                lang = locale.split("-")[0] if locale else "en"
                if lang not in REGUS_SUPPORTED_LANGS:
                    lang = "en"
                link_parts[1] = lang
                item["website"] = f"https://www.regus.com{'/'.join(link_parts)}"
            else:
                item["website"] = f"https://www.regus.com{location['link']}"

            brand = location.get("brand", "Regus")
            item["brand"] = brand
            if wikidata := BRAND_WIKIDATA.get(brand):
                item["brand_wikidata"] = wikidata

            for amenity in location.get("amenities", []):
                if tag := AMENITY_TAGS.get(amenity.get("key")):
                    apply_yes_no(tag, item, True)

            apply_category(Categories.OFFICE_COWORKING, item)
            yield item
