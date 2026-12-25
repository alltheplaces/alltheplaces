import json
from typing import Any, AsyncIterator, Iterable
from urllib.parse import urlencode

from scrapy import Spider
from scrapy.http import Request, TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.items import Feature


class ToyokoInnJPSpider(Spider):
    name = "toyoko_inn_jp"
    item_attributes = {"brand": "東横イン", "brand_wikidata": "Q1320541"}

    def api_request(self, endpoint: str, query: dict, **kwargs: Any) -> Request:
        return Request(
            f"https://www.toyoko-inn.com/api/trpc/public.hotels.{endpoint}?{urlencode({'input': json.dumps({'json': query})})}",
            # Names and addresses are in English without this.
            cookies={"NEXT_LOCALE": "ja"},
            **kwargs,
        )

    async def start(self) -> AsyncIterator[Request]:
        yield self.api_request("list", {})

    def parse(self, response: TextResponse, **kwargs: Any) -> Iterable[Request]:
        for region in response.json()["result"]["data"]["json"]["list"]:
            for area in region["list"]:
                for hotel in area["hotels"]:
                    # Hotels in other countries are on separate websites. "renewal" is closed for renovation,
                    # and other statuses are for hotels that are not open yet.
                    if hotel["country"] == 1 and hotel["hotelStatus"] in ("operation", "opened", "renewal"):
                        yield self.api_request("byId", {"hotelCode": hotel["hotelCode"]}, callback=self.parse_hotel)

    def parse_hotel(self, response: TextResponse) -> Iterable[Feature]:
        hotel = response.json()["result"]["data"]["json"]
        hotel.pop("prefecture")  # A number
        hotel["street_address"] = hotel.pop("address")
        item = DictParser.parse(hotel)
        item["ref"] = hotel["hotelCode"]
        item["branch"] = item.pop("name").removeprefix("東横INN")
        item["country"] = "JP"
        item["website"] = f"https://www.toyoko-inn.com/search/detail/{hotel['hotelCode']}/"
        item["extras"]["fax"] = hotel["faxNumber"]
        # Over a third of the hotels have a date in the last week of September 2007, which can't be right.
        # For hotels under renovation it is the reopening date.
        if hotel["hotelStatus"] != "renewal" and not hotel["openDate"].startswith("2007-09"):
            item["extras"]["start_date"] = hotel["openDate"]
        apply_yes_no(Extras.WIFI, item, hotel["amenity"]["room"]["WIFI"])
        apply_category(Categories.HOTEL, item)
        yield item
