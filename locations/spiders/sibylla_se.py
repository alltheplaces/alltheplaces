import csv
from io import StringIO
from typing import Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS_SE, NAMED_DAY_RANGES_SE, OpeningHours
from locations.items import Feature


class SibyllaSESpider(Spider):
    name = "sibylla_se"
    item_attributes = {"brand": "Sibylla", "brand_wikidata": "Q488643"}
    start_urls = [
        "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWjFfAc-6qMams5k6t2E0ErB7TdQjmf-JQb2CrbbXC4vmMjx6pqDVvd9D3Cx3DHDaUsaB5-snn7Zda/pub?gid=885022684&single=true&output=csv"
    ]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    no_refs = True

    def parse(self, response: Response) -> Iterable[Feature]:
        for row in csv.DictReader(StringIO(response.text)):
            if row["Visa"].lower() != "ja":
                continue
            item = Feature(
                branch=row["Namn"].removeprefix("Sibylla "),
                street_address=row["Gatuadress"],
                city=row["Ort"],
                postcode=row["Postnummer"],
                phone=row["Telefon"] or None,
                lat=row["Latitud"] or None,
                lon=row["Longitud"] or None,
                website="https://www.sibylla.se/vara-sibyllor/",
            )
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(
                row["Öppettider"].replace("alla dagar", "mån-sön"),
                days=DAYS_SE,
                named_day_ranges=NAMED_DAY_RANGES_SE,
            )
            apply_category(Categories.FAST_FOOD, item)
            yield item
