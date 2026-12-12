import uuid
from typing import AsyncIterator, Iterable

from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.user_agents import BROWSER_DEFAULT


class PizzaPizzaCASpider(Spider):
    name = "pizza_pizza_ca"
    item_attributes = {"brand": "Pizza Pizza", "brand_wikidata": "Q1194143"}
    allowed_domains = ["www.pizzapizza.ca"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}
    api_base = "https://www.pizzapizza.ca/ajax/store/api/v1"

    def make_request(self, url: str, callback, **kwargs) -> Request:
        headers = {
            "Referer": "https://www.pizzapizza.ca/",
            "lang": "en",
            "session-token": self.session_token,
            "x-request-id": str(uuid.uuid4()),
        }
        return Request(url, callback=callback, headers=headers, **kwargs)

    async def start(self) -> AsyncIterator[Request]:
        self.session_token = str(uuid.uuid4())
        yield self.make_request(f"{self.api_base}/province_cities", self.parse_provinces)

    def parse_provinces(self, response: Response) -> Iterable[Request]:
        for province in response.json():
            yield self.make_request(
                f"{self.api_base}/search/store_locator?province={province['province']}",
                self.parse_stores,
                cb_kwargs={"province": province["province"], "offset": 0},
            )

    def parse_stores(self, response: Response, province: str, offset: int) -> Iterable[Feature | Request]:
        stores = response.json()["stores"]
        for store in stores:
            item = DictParser.parse(store)
            item.pop("name", None)
            item["phone"] = store["market_phone_number"]
            oh = OpeningHours()
            for rule in store["operating_hours"]:
                oh.add_range(sanitise_day(rule["label"]), rule["start_time"], rule["end_time"], "%I:%M %p")
            item["opening_hours"] = oh
            apply_category(Categories.FAST_FOOD, item)
            yield item
        if len(stores) == 10:
            yield self.make_request(
                f"{self.api_base}/search/store_locator?province={province}&cursor={offset + 10}",
                self.parse_stores,
                cb_kwargs={"province": province, "offset": offset + 10},
            )
