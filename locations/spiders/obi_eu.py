from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_AT, DAYS_CH, DAYS_CZ, DAYS_DE, DAYS_HU, DAYS_IT, DAYS_PL, DAYS_SK, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider

OBI_SHARED_ATTRIBUTES = {"brand": "OBI", "brand_wikidata": "Q300518"}


class ObiEUSpider(JSONBlobSpider):
    name = "obi_eu"
    item_attributes = OBI_SHARED_ATTRIBUTES
    COUNTRY_DAYS_MAPPING = {
        "at": DAYS_AT,
        "ch": DAYS_CH,
        "cz": DAYS_CZ,
        "de": DAYS_DE,
        "hu": DAYS_HU,
        "it": DAYS_IT,
        "pl": DAYS_PL,
        "sk": DAYS_SK,
    }
    start_urls = [f"https://www.obi.de/api/disc/store/locator/country/{country}" for country in COUNTRY_DAYS_MAPPING]
    locations_key = "stores"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name", None)
        item["street_address"] = item.pop("street", None)
        item["opening_hours"] = OpeningHours()
        country = (feature.get("country") or response.url.strip("/").rsplit("/", 1)[-1]).lower()
        if country_days := self.COUNTRY_DAYS_MAPPING.get(country):
            hours = feature.get("hours") or ""
            item["opening_hours"].add_ranges_from_string(hours.replace(".", ""), days=country_days)
        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item
