from typing import AsyncIterator, Iterator

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.geo import country_iseadgg_centroids
from locations.hours import DAYS, DAYS_3_LETTERS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class PrivatbankUASpider(Spider):
    name = "privatbank_ua"
    item_attributes = {"brand": "ПриватБанк", "brand_wikidata": "Q1515015"}

    categories = {
        "branch": Categories.BANK,
        "atm": Categories.ATM,
        "terminal": Categories.PAYMENT_TERMINAL,
    }

    async def start(self) -> AsyncIterator[Request]:
        for kind in self.categories:
            for lat, lon in country_iseadgg_centroids("UA", 48):
                yield Request(
                    "https://map.privatbank.ua/api/map-points/nearby" f"?lat={lat}&lng={lon}&type={kind}&radius=100",
                    cb_kwargs={"kind": kind},
                )

    def parse(self, response: Response, kind: str) -> Iterator[Feature]:
        for point in response.json():
            if point["closed"]:
                continue

            address = point["address"]
            uk = address["addr"]["uk"]
            item = DictParser.parse(point)
            item["lat"] = address["coordinates"]["lat"]
            item["lon"] = address["coordinates"]["lng"]
            item["street_address"] = merge_address_lines(
                [
                    " ".join(filter(None, [uk.get("location_type"), uk.get("location_title")])),
                    uk.get("location_details"),
                ]
            )
            item["city"] = uk.get("city_title")
            item["state"] = uk.get("region")
            item["phone"] = point.get("phones")

            hours = OpeningHours()
            for day, short in zip(DAYS, DAYS_3_LETTERS):
                value = point["work_time"].get("work_time_" + short.lower())
                if not value:
                    continue
                if value in ("----------------", "0000000000000000", "00000000--------"):
                    hours.set_closed(day)
                    continue

                start, end, break_start, break_end = (value[i : i + 4] for i in range(0, 16, 4))
                if break_start == "----":
                    hours.add_range(day, start, end, time_format="%H%M")
                else:
                    hours.add_range(day, start, break_start, time_format="%H%M")
                    hours.add_range(day, break_end, end, time_format="%H%M")
            item["opening_hours"] = hours
            apply_category(self.categories[kind], item)

            yield item
