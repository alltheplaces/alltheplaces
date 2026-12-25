import json
from typing import Any
from urllib.parse import unquote_plus

from scrapy import Spider
from scrapy.http import Request, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature


class NormaSpider(Spider):
    name = "norma"
    item_attributes = {"brand": "Norma", "brand_wikidata": "Q450180"}
    start_urls = [
        "https://www.norma-online.de/ext/vendors/maplibre/norma.geojson",
        "https://www.norma.fr/ext/vendors/maplibre/norma.geojson",
    ]
    store_finders = {
        "N06": ("AT", "https://www.norma-online.de/at/filialfinder/suchergebnis"),
        "N07": ("CZ", "https://www.norma-online.de/cz/filialfinder/suchergebnis"),
        "N08": ("FR", "https://www.norma.fr/fr/magasins/resultat-de-la-recherche"),
    }

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for feature in response.json()["features"]:
            country, url = self.store_finders.get(
                feature["properties"]["id"][:3], ("DE", "https://www.norma-online.de/de/filialfinder/suchergebnis")
            )
            lon, lat = feature["geometry"]["coordinates"]
            # The store finder has the opening hours, but only returns the store closest to the coordinates.
            yield Request(f"{url}?lng={lon}&lat={lat}&r=300", self.parse_store, cb_kwargs={"country": country})

    def parse_store(self, response: Response, country: str) -> Any:
        store = json.loads(unquote_plus(response.xpath("//a/@href").re_first(r"javascript:showMap\((.+)\)")))
        item = Feature()
        item["ref"] = store["fmsLocationId"]
        item["street_address"] = store["fmsGeoStreet"]
        item["city"] = store["fmsCity"]
        item["postcode"] = store["fmsPostalCode"]
        item["country"] = country
        item["lat"] = store["geoCoordinate"]["latitude"]
        item["lon"] = store["geoCoordinate"]["longitude"]
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(store["fmsOpeningHours"], DAYS_DE)
        apply_category(Categories.SHOP_SUPERMARKET, item)
        yield item
