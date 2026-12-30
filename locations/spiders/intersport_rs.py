from typing import Any, Iterable

import chompjs
from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class IntersportRSSpider(Spider):
    name = "intersport_rs"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://www.intersport.rs/gde-kupiti.html"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        script = response.xpath('//script[contains(text(), "var shops = ")]/text()').get()
        shops = chompjs.parse_js_object(script.split("var shops = ", 1)[1])
        for shop in shops:
            item = Feature()
            item["ref"] = shop["id"]
            item["branch"] = shop["name"].removeprefix("INTERSPORT ")
            item["street"] = shop["delivery_address"]
            item["housenumber"] = shop["street_number"]
            item["city"] = shop["city_id"]
            item["lat"] = shop["latitude"]
            item["lon"] = shop["longitude"]
            item["email"] = shop["email"]
            item["phone"] = shop["phone"]

            hours = shop["working_hours"]
            for day, replacement in (("radnim danima", "Mo-Fr"), ("subotom", "Sa"), ("nedeljom", "Su")):
                hours = hours.replace(day, replacement)
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours)

            apply_category(Categories.SHOP_SPORTS, item)
            yield item
