import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class GlobalPetFoodsCASpider(Spider):
    name = "global_pet_foods_ca"
    item_attributes = {"brand": "Global Pet Foods", "brand_wikidata": "Q57985699"}
    start_urls = ["https://globalpetfoods.com/"]

    @staticmethod
    def clean_time(value: str) -> str:
        return re.sub(r"(\d)\s*([aApP][mM])$", r"\1 \2", value.strip())

    def parse(self, response: Response, **kwargs: Any) -> Any:
        script = response.xpath('//script[contains(text(), "window.storeLocations")]').get()
        pos = script.index("Object.assign(") + len("Object.assign(")
        decoder = json.JSONDecoder(strict=False)
        stores = {}
        while True:
            while script[pos] in " \t\r\n,":
                pos += 1
            if script[pos] == ")":
                break
            batch, pos = decoder.raw_decode(script, pos)
            stores.update(batch)

        for store in stores.values():
            item = Feature()
            item["ref"] = store["locationId"]
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
            item["phone"] = store["phone"]
            item["email"] = store["corporate_email"]
            item["website"] = store["web_address"]
            item["street_address"] = ", ".join(store["address"][:-2])
            city, state, postcode_a, postcode_b = store["address"][-2].rsplit(" ", 3)
            item["city"] = city
            item["state"] = state
            item["postcode"] = f"{postcode_a} {postcode_b}"

            oh = OpeningHours()
            for day, spec in store["hours"].items():
                times = re.findall(r"\d{1,2}:\d{2}\s*[aApP][mM]", spec)
                if len(times) >= 2:
                    oh.add_range(day, self.clean_time(times[0]), self.clean_time(times[1]), "%I:%M %p")
                elif "closed" in spec.lower():
                    oh.set_closed(day)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_PET, item)

            yield item
