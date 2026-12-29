import re
from typing import Any, AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.spiders.correos_mailboxes_es import CorreosMailboxesESSpider


class CorreosCitypaqESSpider(Spider):
    name = "correos_citypaq_es"
    item_attributes = {
        "brand": "CityPaq",
        "brand_wikidata": "Q110748819",
        "operator": "Correos",
        "operator_wikidata": "Q776605",
    }
    allowed_domains = ["api1.correos.es"]

    async def start(self) -> AsyncIterator[JsonRequest]:
        # The office finder returns at most 2,000 lockers per search. 400 km around these postcodes covers the
        # mainland, the islands, Ceuta and Melilla with every search under the cap.
        for postcode in [
            "28013",
            "08001",
            "41001",
            "15001",
            "46001",
            "48001",
            "07001",
            "35001",
            "38001",
            "51001",
            "52001",
        ]:
            yield JsonRequest(
                f"{CorreosMailboxesESSpider.API}?text={postcode}&searchType=otros&distance=400000",
                headers=CorreosMailboxesESSpider.HEADERS,
            )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        lockers = response.json()["others"]["citypaqs"]
        if len(lockers) >= 2000:
            self.crawler.stats.inc_value("atp/correos_citypaq_es/saturated_search")
        for locker in lockers:
            if locker["isPrivate"]:
                # Inside workplaces, schools and residential buildings, for their own users only.
                continue
            item = Feature()
            item["ref"] = locker["citypaqId"]
            item["lat"], item["lon"] = locker["latitude"], locker["longitude"]
            item["branch"] = locker["channelDetail"].removeprefix("Citypaq ")
            item["street_address"] = locker["address"].split(f", {locker['postalCode']}")[0]
            item["postcode"] = locker["postalCode"]
            item["city"] = locker["cityName"]
            item["state"] = locker["provinceName"]
            item["opening_hours"] = OpeningHours()
            # "L08:30-20:30,m08:30-20:30,x...,j...,v...,s-,d-", Monday to Sunday.
            for day, rule in zip(DAYS, locker["timetables"]["desMondayToFriday"].split(",")):
                if ranges := re.findall(r"(\d{2}:\d{2})-(\d{2}:\d{2})", rule):
                    for open_time, close_time in ranges:
                        item["opening_hours"].add_range(day, open_time, close_time)
                else:
                    item["opening_hours"].set_closed(day)
            apply_category(Categories.PARCEL_LOCKER, item)
            yield item
