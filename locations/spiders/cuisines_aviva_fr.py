import json
import re

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature


class CuisinesAvivaFRSpider(Spider):
    name = "cuisines_aviva_fr"
    item_attributes = {"brand": "Cuisines AvivA", "brand_wikidata": "Q114905331"}
    start_urls = ["https://www.cuisines-aviva.com/magasins-cuisines"]

    def parse(self, response: Response):
        text = response.text.replace('\\"', '"')
        for match in re.finditer(r'\{"id":\d+,"slug":"[^"]+"', text):
            start = match.start()
            depth = 0
            for i, char in enumerate(text[start:]):
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        store = json.loads(text[start : start + i + 1])
                        item = Feature()
                        item["ref"] = str(store["id"])
                        item["branch"] = store["title"].removeprefix("Cuisines AvivA ")
                        item["lat"] = store["latitude"]
                        item["lon"] = store["longitude"]
                        item["street_address"] = store["address"]["street"]
                        item["city"] = store["address"]["city"]
                        item["postcode"] = store["address"]["zipcode"]
                        item["phone"] = store["phone"]
                        item["website"] = response.urljoin(f"/magasins-cuisines/{store['slug']}")
                        item["extras"]["ref:google:place_id"] = store["google_maps"]["place_id"]
                        oh = OpeningHours()
                        for spec in store["google_micro_data"]["openingHoursSpecification"]:
                            if "dayOfWeek" in spec:
                                oh.add_range(spec["dayOfWeek"], spec["opens"], spec["closes"])
                        item["opening_hours"] = oh
                        apply_category(Categories.SHOP_KITCHEN, item)
                        yield item
                        break
