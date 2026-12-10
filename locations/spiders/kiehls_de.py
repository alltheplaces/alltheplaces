from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import Request, Response

from locations.dict_parser import DictParser
from locations.geo import point_locations
from locations.hours import DAYS_DE, OpeningHours
from locations.items import Feature


class KiehlsDESpider(Spider):
    name = "kiehls_de"
    item_attributes = {
        "brand": "Kiehl's",
        "brand_wikidata": "Q3196447",
    }

    async def start(self) -> AsyncIterator[Request]:
        for lat, lon in point_locations("eu_centroids_20km_radius_country.csv", "DE"):
            url = "https://www.kiehls.de/on/demandware.store/Sites-kiehls-de-Site/de_DE/Stores-Search?lat={}&long={}&ajax=true"
            yield Request(url=url.format(lat, lon))

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for store in response.json()["storelocatorresults"]["stores"]:
            item = DictParser.parse(store)
            if hours := store.get("hours"):
                try:
                    item["opening_hours"] = OpeningHours()
                    item["opening_hours"].add_ranges_from_string(hours, days=DAYS_DE)
                except Exception as e:
                    self.logger.warning(f"Failed to parse opening hours: {hours}, {e}")
            yield item
