import re
from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, TextResponse

from locations.categories import Categories, apply_category
from locations.geo import point_locations
from locations.hours import CLOSED_IT, DAYS_IT, DELIMITERS_IT, OpeningHours
from locations.items import Feature


class GeneraliITSpider(Spider):
    name = "generali_it"
    item_attributes = {"brand": "Generali", "brand_wikidata": "Q670482", "name": "Generali"}
    allowed_domains = ["trovastrutture.generali.it"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        # The search returns agencies within a fixed 15 km radius; this ~25 km grid leaves only small coastal and border gaps.
        for lat, lon in point_locations("eu_centroids_20km_radius_country.csv", "IT"):
            yield JsonRequest(
                url="https://trovastrutture.generali.it/api/agenziebyposizioneorcodice",
                data={"latitudine": lat, "longitudine": lon},
                method="POST",
                callback=self.parse,
            )

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        for agency in response.json():
            item = Feature()
            item["ref"] = agency.get("codiceAgenzia")
            item["lat"] = agency.get("latitudine")
            item["lon"] = agency.get("longitudine")
            item["branch"] = agency.get("titolo")
            item["street_address"] = agency.get("indirizzo")
            item["phone"] = agency.get("tel")
            item["city"] = agency.get("comune")
            item["state"] = agency.get("provincia")
            apply_category(Categories.OFFICE_INSURANCE, item)

            # Half days read e.g. "MARMAT: MAT.CHIUSO/14:30-18:00" or "VEN: 09:00-13:00/POM.CHIUSO".
            hours = " ".join(
                f"{(entry.get('giorni') or '').removesuffix('MAT')} {entry.get('orari') or ''}"
                for entry in agency.get("orariApertura") or []
            )
            hours = re.sub(r"(MAT|POM)\.CHIUSO", "", hours)
            # Some agencies list every day as closed, which means no hours are published.
            if re.search(r"\d\d:\d\d", hours):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_ranges_from_string(
                    hours, days=DAYS_IT, delimiters=DELIMITERS_IT, closed=CLOSED_IT
                )
            yield item
