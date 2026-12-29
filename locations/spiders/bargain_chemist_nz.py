import html
import json
import re
from typing import Iterable

from scrapy import Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class BargainChemistNZSpider(Spider):
    name = "bargain_chemist_nz"
    item_attributes = {"brand": "Bargain Chemist", "brand_wikidata": "Q111017590"}
    start_urls = ["https://www.bargainchemist.co.nz/pages/find-a-store"]

    def parse(self, response: TextResponse, **kwargs) -> Iterable[Feature]:
        for store in response.css("script.location-json::text").getall():
            store = json.loads(store)
            item = Feature()
            item["ref"] = store["name"]
            item["branch"] = store["name"]
            item["street_address"] = merge_address_lines([store["store_address_1"], store["store_address_2"]])
            item["phone"] = store["phone"]
            item["email"] = store["email"]
            item["lon"], item["lat"] = re.search(
                r"!2d(-?[\d.]+)!3d(-?[\d.]+)", html.unescape(store["map_embed"])
            ).groups()

            hours = OpeningHours()
            for day_name, times in store["hours"].items():
                if day := sanitise_day(day_name):
                    open_time, close_time = times.replace(" ", "").split("-")
                    hours.add_range(day, open_time, close_time, time_format=["%I%p", "%I.%M%p", "%I:%M%p"])
            item["opening_hours"] = hours

            apply_category(Categories.PHARMACY, item)
            yield item
