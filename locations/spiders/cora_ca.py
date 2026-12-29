from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature

DAYS_BY_NAME = {
    "monday": DAYS[0],
    "tuesday": DAYS[1],
    "wednesday": DAYS[2],
    "thursday": DAYS[3],
    "friday": DAYS[4],
    "saturday": DAYS[5],
    "sunday": DAYS[6],
}


class CoraCASpider(Spider):
    name = "cora_ca"
    item_attributes = {"brand": "Cora", "brand_wikidata": "Q2996960"}
    allowed_domains = ["www.chezcora.com"]

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.chezcora.com/wp-json/wp/v2/restaurant?per_page=100&page=1")

    def parse(self, response: TextResponse) -> Iterable[Feature | Request]:
        for location in response.json():
            meta = location["meta"]
            if meta["restaurant_closed"]:
                continue
            item = Feature()
            item["ref"] = meta["cora_api_id"]
            item["branch"] = meta["name"]
            item["street_address"] = meta["address"]
            item["city"] = meta["city"]
            item["state"] = meta["province"]
            item["postcode"] = meta["postalcode"]
            item["phone"] = meta["phone_number"]
            item["email"] = meta["email"]
            item["lat"] = meta["map_lat"]
            item["lon"] = meta["map_lng"]
            item["website"] = location["link"]
            item["extras"]["ref:google:place_id"] = meta["google_place_id"]
            oh = OpeningHours()
            for day_name, day in DAYS_BY_NAME.items():
                hours = meta[f"{day_name}_hours"]
                if hours["open"]:
                    oh.add_range(day, hours["open"], hours["close"], time_format="%H:%M")
                else:
                    oh.set_closed(day)
            item["opening_hours"] = oh
            apply_category(Categories.RESTAURANT, item)
            yield item
        if next_page := response.headers.get("Link", b"").decode():
            for part in next_page.split(","):
                if 'rel="next"' in part:
                    yield response.follow(part.split(";")[0].strip(" <>"))
