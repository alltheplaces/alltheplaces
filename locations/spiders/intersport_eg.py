import re
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class IntersportEGSpider(Spider):
    name = "intersport_eg"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    start_urls = ["https://sl-front.proguscommerce.com/api/locations?shopId=3330&shop=5968da-2.myshopify.com"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for location in response.json():
            item = DictParser.parse(location)
            item["branch"] = item.pop("name")
            # The feed's "city" is the governorate and its "province" the city or district
            item["state"] = location["city"]
            item["city"] = location["province"]
            item["phone"] = location["phone"].strip("�")

            if match := re.fullmatch(r"From (\d{1,2}:\d{2} [ap]m) to (\d{1,2}:\d{2} [ap]m)", location["openingHours"]):
                item["opening_hours"] = OpeningHours()
                item["opening_hours"].add_days_range(DAYS, *match.groups(), time_format="%I:%M %p")

            apply_category(Categories.SHOP_SPORTS, item)
            yield item
