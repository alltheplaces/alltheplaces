import re
from typing import AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import JsonRequest, Request, Response

from locations.categories import Categories, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature


class CasinoBarriereSpider(Spider):
    name = "casino_barriere"
    item_attributes = {"name": "Casino Barrière", "brand": "Casino Barrière", "brand_wikidata": "Q3117483"}

    async def start(self) -> AsyncIterator[Request]:
        yield Request("https://www.casinosbarriere.com/restaurants-et-bars", callback=self.parse_token)

    def parse_token(self, response: Response) -> Iterable[JsonRequest]:
        token = re.search(r'storyblokProdToken:"(.+?)"', response.text).group(1)
        yield JsonRequest(
            f"https://api.storyblok.com/v2/cdn/stories?token={token}&filter_query[component][in]=Casino&per_page=100"
        )

    def parse(self, response: Response, **kwargs) -> Iterable[Feature]:
        for location in response.json()["stories"]:
            location.update(location.pop("content"))
            item = DictParser.parse(location)
            item.pop("name")
            item["ref"] = location["uuid"]
            item["branch"] = location["name"].strip().removeprefix("Casino ")
            item["street_address"] = item.pop("addr_full")
            item["city"] = None
            item["website"] = "https://www.casinosbarriere.com/" + location["webUrl"]["cached_url"].removeprefix(
                "website-casinos/"
            )
            item["opening_hours"] = self.parse_hours(location["casinoOpeningClosingTime"])
            apply_category(Categories.CASINO, item)
            apply_yes_no("fee", item, not location["freeAccess"], apply_positive_only=False)
            yield item

    def parse_hours(self, hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for day, rule in hours["weekday"].items():
            if rule["closed"]:
                oh.set_closed(day)
            for time_range in rule["ranges"]:
                oh.add_range(day, time_range["from"], time_range["to"])
        return oh
