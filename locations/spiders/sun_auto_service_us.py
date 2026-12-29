import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class SunAutoServiceUSSpider(Spider):
    name = "sun_auto_service_us"
    item_attributes = {"brand": "Sun Auto Service", "brand_wikidata": "Q118383798"}
    start_urls = ["https://www.sun.auto/locations"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.xpath('//*[@class="store-card"]'):
            item = Feature()
            item["ref"] = location.xpath('.//*[@class="store-card-fid"]/text()').get("").removeprefix("Store No. ")
            item["name"] = location.xpath("@data-store-name").get()
            item["branch"] = location.xpath("@data-city").get()
            item["street_address"] = location.xpath("@data-street").get()
            item["city"] = location.xpath("@data-city").get()
            item["state"] = location.xpath("@data-state").get()
            item["postcode"] = location.xpath("@data-zip").get()
            item["lat"] = location.xpath("@data-lat").get()
            item["lon"] = location.xpath("@data-lng").get()
            item["website"] = location.xpath('.//*[@class="store-card-title"]/a/@href').get()
            item["phone"] = location.xpath('.//a[@class="store-card-phone-link"]/@href').get("").removeprefix("tel:")

            item["opening_hours"] = OpeningHours()
            for day, hours in zip(["Su"] + DAYS[:6], json.loads(location.xpath(".//@data-store-hours").get("[]"))):
                if hours:
                    item["opening_hours"].add_range(
                        day, *(f"{minutes // 60:02}:{minutes % 60:02}" for minutes in hours)
                    )
                else:
                    item["opening_hours"].set_closed(day)

            apply_category(Categories.SHOP_CAR_REPAIR, item)
            yield item
