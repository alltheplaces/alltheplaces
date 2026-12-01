import json
import re
from typing import Iterable

import scrapy
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature


class LaderachSpider(scrapy.Spider):
    name = "laderach"
    item_attributes = {"brand": "Läderach", "brand_wikidata": "Q1437143"}
    start_urls = [
        "https://laderach.com/us-en/store_locator/location/searchLocations?current_page=cms_page_view&type=by_radius"
    ]

    def parse(self, response: TextResponse) -> Iterable[Feature]:
        coords = {}
        for store_id, lat_lng in json.loads(response.xpath("//@data-stores-locations").get()):
            match = re.search(r"lat: ([\d.-]+), lng: ([\d.-]+)", lat_lng)
            coords[store_id] = (match.group(1), match.group(2))

        for store in response.xpath('//li[contains(@class, "location")]'):
            name = " ".join(store.xpath('.//span[@class="location-name"]/text()').get().split())
            if "(No Shop)" in name or name.startswith("Parkhaus"):
                continue

            item = Feature()
            item["ref"] = store.xpath('.//div[@class="details"]/@id').get().removeprefix("mw-location_details_")
            item["addr_full"] = " ".join(
                " ".join(store.xpath('.//span[contains(@class, "location-address")]//text()').getall()).split()
            )
            if phone := store.xpath('.//a[starts-with(@href, "tel:")]/@href').get():
                item["phone"] = phone.removeprefix("tel:")
            item["lat"], item["lon"] = coords[item["ref"]]

            if name not in ("Läderach", "Laderach"):
                item["branch"] = (
                    name.removeprefix("Läderach - ")
                    .removeprefix("Laderach - ")
                    .removeprefix("Läderach ")
                    .removeprefix("Laderach ")
                )

            apply_category(Categories.SHOP_CHOCOLATE, item)
            yield item
