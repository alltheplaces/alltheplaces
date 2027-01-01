import json
from typing import Iterable

import scrapy
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.linked_data_parser import LinkedDataParser


class MotelOneSpider(scrapy.Spider):
    name = "motel_one"
    item_attributes = {"brand": "Motel One", "brand_wikidata": "Q391080"}
    start_urls = ["https://www.motel-one.com/en/hotels/all-locations/"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[scrapy.Request]:
        # The page embeds a Nuxt payload: a flat array where object values are indices into it.
        data = json.loads(response.xpath('//script[@id="__NUXT_DATA__"]/text()').get())

        def deref(value):
            return data[value] if isinstance(value, int) else value

        for entry in data:
            if not isinstance(entry, dict) or "synxisHotelId" not in entry or deref(entry["brand"]) != "MOTELONE":
                continue
            location = deref(entry["location"])
            yield scrapy.Request(
                url=response.urljoin(deref(deref(entry["link"])["href"])),
                callback=self.parse_hotel,
                cb_kwargs={
                    "ref": str(deref(entry["hotelId"])),
                    "lat": deref(location["latitude"]),
                    "lon": deref(location["longitude"]),
                },
            )

    def parse_hotel(self, response: TextResponse, ref: str, lat: float, lon: float) -> Iterable[Feature]:
        item = LinkedDataParser.parse(response, "Hotel")
        item["ref"] = ref
        item["lat"] = lat
        item["lon"] = lon
        item["branch"] = item.pop("name").removeprefix("Motel One ")
        if item.get("country") == "FR":
            fr_url = response.xpath('//link[@rel="alternate"][@hreflang="fr"]/@href').get()
            if fr_url:
                item["website"] = fr_url
        apply_category(Categories.HOTEL, item)
        yield item
