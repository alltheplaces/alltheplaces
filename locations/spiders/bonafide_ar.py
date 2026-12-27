import json
import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines

STORE_PATTERN = re.compile(
    r'(BONAFIDE [^,]+),([^,]+),([^,]+),([^,]+),([^,]+),([^,]+),(-?[\d.]+),(-?[\d.]+),([^,]+),"([^"]*)"'
)


class BonafideARSpider(Spider):
    name = "bonafide_ar"
    item_attributes = {"brand": "Bonafide", "brand_wikidata": "Q62122746"}
    start_urls = ["https://www.bonafide.com.ar/locales"]

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Feature]:
        data = json.loads(response.xpath('//script[@id="__NEXT_DATA__"]/text()').get())
        stores = next(
            section["data"]["sucursales"]
            for section in data["props"]["pageProps"]["page"]["sections"]
            if section["name"] == "InstitutionalSucursales"
        )
        for name, street, number, city, postcode, state, lat, lon, phone, hours in STORE_PATTERN.findall(
            stores.split("BusinessHours ", 1)[1]
        ):
            item = Feature()
            item["ref"] = f"{name}-{street}-{number}"
            item["branch"] = name.removeprefix("BONAFIDE ")
            item["street_address"] = merge_address_lines([street, number])
            item["city"] = city
            item["postcode"] = postcode
            item["state"] = state
            item["lat"] = lat
            item["lon"] = lon
            if phone != "Sin teléfono":
                item["phone"] = phone
            oh = OpeningHours()
            for day_hours in hours.split(";"):
                times = day_hours.split(",")
                for i in range(1, len(times), 2):
                    oh.add_range(DAYS[int(times[0]) - 1], times[i], times[i + 1], time_format="%H:%M:%S")
            item["opening_hours"] = oh
            apply_category(Categories.CAFE, item)
            yield item
