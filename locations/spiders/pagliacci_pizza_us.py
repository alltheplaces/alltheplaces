from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class PagliacciPizzaUSSpider(Spider):
    name = "pagliacci_pizza_us"
    item_attributes = {"brand": "Pagliacci Pizza", "brand_wikidata": "Q7124370"}
    allowed_domains = ["nd3zibh7.api.sanity.io"]
    start_urls = [
        "https://nd3zibh7.api.sanity.io/v2021-08-31/data/query/production?query=%2A%5B_type%3D%3D%22location%22%5D%7BstoreNumber%2C%20name%2C%20%22slug%22%3A%20slug.current%2C%20location%2C%20businessListing%7D"
    ]

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url=url)

    def parse(self, response):
        for location in response.json()["result"]:
            item = DictParser.parse(location["businessListing"]["address"])
            item["ref"] = location["storeNumber"]
            item["branch"] = location["name"]
            item["lat"] = location["location"]["lat"]
            item["lon"] = location["location"]["lng"]
            item["website"] = f"https://www.pagliacci.com/locations/{location['slug']}"

            item["opening_hours"] = OpeningHours()
            for spec in location["businessListing"]["openingHours"]:
                item["opening_hours"].add_days_range(spec["dayOfWeek"], spec["opens"], spec["closes"])

            apply_category(Categories.RESTAURANT, item)
            yield item
