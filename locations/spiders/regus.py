import math
from typing import Any, AsyncIterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.items import Feature

# IWG brands with verified NSI entries
BRAND_WIKIDATA = {
    "Regus": "Q130240418",
    "Spaces": "Q87629680",
}

# Regus-supported language codes per country (ISO 3166-1 alpha-2 -> lang code).
# Used to localize website URLs: /{lang}/{country}/{id}
# Defaults to "en" for unlisted countries.
COUNTRY_LANG = {
    "AR": "es",  # Argentina
    "AT": "de",  # Austria
    "AU": "en",  # Australia
    "BE": "nl",  # Belgium (Flanders majority)
    "BR": "pt",  # Brazil
    "CA": "en",  # Canada (English majority)
    "CH": "de",  # Switzerland (German majority)
    "CL": "es",  # Chile
    "CN": "zh",  # China
    "CO": "es",  # Colombia
    "CZ": "en",  # Czechia (no cs support)
    "DE": "de",  # Germany
    "DK": "en",  # Denmark (no da support)
    "EG": "ar",  # Egypt
    "ES": "es",  # Spain
    "FI": "en",  # Finland (no fi support)
    "FR": "fr",  # France
    "GB": "en",  # United Kingdom
    "GR": "en",  # Greece (no el support)
    "HK": "zh",  # Hong Kong
    "HU": "en",  # Hungary (no hu support)
    "ID": "en",  # Indonesia (no id support)
    "IE": "en",  # Ireland
    "IN": "en",  # India
    "IT": "it",  # Italy
    "JP": "ja",  # Japan
    "KR": "ko",  # South Korea
    "LU": "fr",  # Luxembourg
    "MA": "fr",  # Morocco
    "MC": "fr",  # Monaco
    "MX": "es",  # Mexico
    "MY": "en",  # Malaysia
    "NL": "nl",  # Netherlands
    "NO": "en",  # Norway (no no support)
    "NZ": "en",  # New Zealand
    "PE": "es",  # Peru
    "PH": "en",  # Philippines
    "PL": "pl",  # Poland
    "PT": "pt",  # Portugal
    "RO": "en",  # Romania (no ro support)
    "RU": "ru",  # Russia
    "SA": "ar",  # Saudi Arabia
    "SE": "en",  # Sweden (no sv support)
    "SG": "en",  # Singapore
    "TH": "en",  # Thailand (no th support)
    "TN": "fr",  # Tunisia
    "TR": "tr",  # Turkey
    "TW": "zh",  # Taiwan
    "AE": "ar",  # United Arab Emirates
    "US": "en",  # United States
    "VE": "es",  # Venezuela
    "ZA": "en",  # South Africa
}

# Amenities from search-geo-locations mappable to OSM tags
AMENITY_TAGS = {
    "WheelchairAccessible": ("wheelchair", "yes"),
    "OnsiteParking": ("parking", "yes"),
    "CafeAndBaristaCoffee": ("cafe", "yes"),
    "OnsiteRestaurant": ("restaurant", "yes"),
    "GymAndFitnessRoom": ("gym", "yes"),
    "Showers": ("showers", "yes"),
    "OutdoorTerrace": ("outdoor_seating", "yes"),
}


class RegusSpider(Spider):
    name = "regus"
    custom_settings = {"ROBOTSTXT_OBEY": False, "COOKIES_ENABLED": False}

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.seen_ids: set[int] = set()

    async def start(self) -> AsyncIterator[Any]:
        yield Request(
            url="https://www.regus.com/api/v3/alllocationspins?locale=en",
            callback=self.parse_pins,
        )

    def parse_pins(self, response: Response, **kwargs: Any) -> Any:
        pins = response.json()
        for lat, lng in self._compute_query_points(pins):
            yield Request(
                url=f"https://www.regus.com/api/v3/search-geo-locations?lang=en&lat={lat}&lng={lng}&take=200&skip=0",
                callback=self.parse_search,
                cb_kwargs={"lat": lat, "lng": lng, "skip": 0},
            )

    def parse_search(self, response: Response, lat: float, lng: float, skip: int, **kwargs: Any) -> Any:
        data = response.json()
        results = data.get("geoResults", [])
        total = data.get("totalGeoResults", 0)

        for loc in results:
            loc_id = loc["id"]
            if loc_id in self.seen_ids:
                continue
            self.seen_ids.add(loc_id)
            yield self.parse_location(loc)

        if skip + len(results) < total:
            yield Request(
                url=f"https://www.regus.com/api/v3/search-geo-locations?lang=en&lat={lat}&lng={lng}&take=200&skip={skip + 200}",
                callback=self.parse_search,
                cb_kwargs={"lat": lat, "lng": lng, "skip": skip + 200},
            )

    def parse_location(self, location: dict[str, Any]) -> Any:
        item = Feature()
        item["ref"] = str(location["id"])
        item["lat"] = location["latitude"]
        item["lon"] = location["longitude"]
        item["branch"] = location["name"]
        item["country"] = location["countryIso2Code"]

        # Address ends with ISO3 country code; strip it
        address = location["address"]
        parts = address.rsplit(", ", 1)
        if len(parts) == 2 and len(parts[1]) == 3 and parts[1].isalpha():
            item["addr_full"] = parts[0]
        else:
            item["addr_full"] = address

        # Localize website URL: replace lang segment with country's language
        # link comes as /{lang}/{country}/{id} from the API (always lang=en in our requests)
        link_parts = location["link"].split("/")
        if len(link_parts) >= 4:
            lang = COUNTRY_LANG.get(location["countryIso2Code"], "en")
            link_parts[1] = lang
            item["website"] = f"https://www.regus.com{'/'.join(link_parts)}"
        else:
            item["website"] = f"https://www.regus.com{location['link']}"

        # Brand: set per-item since regus.com lists multiple IWG brands
        brand = location.get("brand", "Regus")
        item["brand"] = brand
        if wikidata := BRAND_WIKIDATA.get(brand):
            item["brand_wikidata"] = wikidata

        # Amenities mappable to OSM tags
        for amenity in location.get("amenities", []):
            if tag := AMENITY_TAGS.get(amenity.get("key")):
                item["extras"][tag[0]] = tag[1]

        # Opening hours are not displayed anywhere on the public site.
        # They are available per-location from the API at
        # https://www.regus.com/api/v3/openinghours?culture=en&centerNumber=<id>
        # but were intentionally not scraped (staffed hours only, not access hours).

        apply_category(Categories.OFFICE_COWORKING, item)
        return item

    @staticmethod
    def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
        )
        return 2 * r * math.asin(math.sqrt(a))

    def _compute_query_points(self, pins: list[dict[str, Any]]) -> list[tuple[float, float]]:
        """Greedy grid: compute minimal query points to cover all pins within 95km."""
        radius_km = 95
        grid_size = 0.9

        grid: dict[tuple[float, float], list[dict[str, Any]]] = {}
        for p in pins:
            cell = (round(p["latitude"] / grid_size) * grid_size, round(p["longitude"] / grid_size) * grid_size)
            grid.setdefault(cell, []).append(p)

        query_points: list[tuple[float, float]] = []
        covered: set[int] = set()

        for _, cell_pins in sorted(grid.items(), key=lambda x: -len(x[1])):
            uncovered = [p for p in cell_pins if p["id"] not in covered]
            if not uncovered:
                continue
            avg_lat = sum(p["latitude"] for p in uncovered) / len(uncovered)
            avg_lng = sum(p["longitude"] for p in uncovered) / len(uncovered)
            query_points.append((avg_lat, avg_lng))
            for p in pins:
                if (
                    p["id"] not in covered
                    and self._haversine(avg_lat, avg_lng, p["latitude"], p["longitude"]) <= radius_km
                ):
                    covered.add(p["id"])

        return query_points
