from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response
from w3lib.url import add_or_replace_parameter

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS, OpeningHours

# The source has already lost the accented letter in these names.
CITY_FIXES = {
    "C\ufffdcuta": "Cúcuta",
    "Puerto Boyac\ufffd": "Puerto Boyacá",
}
# Coordinates are in a different town from the store's own city.
WRONG_LOCATION = {"1022", "1384", "1385", "1396", "1433"}
# Street is copied from a store in another city, but the coordinates are in the right one.
WRONG_STREET = {"1553", "1554", "1624", "1625"}


class OlimpicaCOSpider(Spider):
    name = "olimpica_co"
    item_attributes = {"brand": "Olímpica", "brand_wikidata": "Q24749847"}
    allowed_domains = ["www.olimpica.com"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        for latitude, longitude in country_iseadgg_centroids("CO", 48):
            yield JsonRequest(
                url=f"https://www.olimpica.com/api/checkout/pub/pickup-points?geoCoordinates={longitude};{latitude}"
            )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for entry in response.json()["items"]:
            address = entry["pickupPoint"]["address"]
            # Some stores are listed twice, e.g. as "1405" and "1405pp".
            ref = address["addressId"].lower().removesuffix("pp")
            if ref == "1013expo" or ref in WRONG_LOCATION:  # 1013expo is a second pickup desk for store 1013
                continue

            item = DictParser.parse(address)
            item["ref"] = ref
            item["lon"], item["lat"] = address["geoCoordinates"]
            item["city"] = CITY_FIXES.get(address["city"], address["city"])
            item["street_address"] = item.pop("street")
            if ref in WRONG_STREET:
                item["street_address"] = None

            item["opening_hours"] = OpeningHours()
            for rule in entry["pickupPoint"]["businessHours"] or []:
                item["opening_hours"].add_range(
                    DAYS[rule["DayOfWeek"] - 1], rule["OpeningTime"], rule["ClosingTime"], time_format="%H:%M:%S"
                )

            apply_category(Categories.SHOP_SUPERMARKET, item)

            yield item

        paging = response.json()["paging"]
        if paging["page"] < paging["pages"]:
            yield JsonRequest(url=add_or_replace_parameter(response.url, "page", str(paging["page"] + 1)))
