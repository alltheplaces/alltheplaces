from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours


class LegitZASpider(Spider):
    name = "legit_za"
    item_attributes = {"brand": "LEGiT", "brand_wikidata": "Q122959274"}
    start_urls = ["https://store-locator-shopify-app-d9f525452f2f.herokuapp.com/api/stores?brand=LEGIT"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            if location["status"] != "Open":
                continue
            item = DictParser.parse(location)
            item["ref"] = location["keywords_identifier"]
            item["branch"] = item.pop("name").replace("LEGiT", "").strip()
            item["country"] = location["country_name"]
            item["state"] = location["province"]
            item["phone"] = location.get("contact_number")
            item["opening_hours"] = OpeningHours()
            for day in DAYS_FULL:
                hours = location["operating_hours"][day.lower()]
                if hours["open"] and hours["close"]:
                    item["opening_hours"].add_range(day, hours["open"], hours["close"], "%H:%M:%S")
                else:
                    item["opening_hours"].set_closed(day)
            apply_category(Categories.SHOP_CLOTHES, item)
            yield item
