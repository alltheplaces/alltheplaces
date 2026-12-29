from typing import Any, Iterable

import chompjs
from scrapy import Request, Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.react_server_components import parse_rsc


class IntersportNOSpider(Spider):
    name = "intersport_no"
    item_attributes = {"brand": "Intersport", "brand_wikidata": "Q666888"}
    allowed_domains = ["www.intersport.no"]
    start_urls = ["https://www.intersport.no/butikker"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Request]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(obj[1] for obj in map(chompjs.parse_js_object, scripts) if len(obj) > 1).encode()
        for store in DictParser.get_nested_key(dict(parse_rsc(rsc)), "stores"):
            if "intersport" not in store["name"].lower():
                continue
            item = Feature()
            item["ref"] = store["_id"]
            item["branch"] = store["name"].removeprefix("Intersport ").removeprefix("INTERSPORT ")
            item["street"] = store["address"]["streetName"]
            item["housenumber"] = store["address"]["streetNumber"]
            item["postcode"] = store["address"]["zipcode"]
            item["city"] = store["address"]["city"]
            item["lat"] = store["lat"]
            item["lon"] = store["lng"]
            item["image"] = (store.get("image") or {}).get("src")
            item["opening_hours"] = self.parse_opening_hours(store["openingHours"])
            apply_category(Categories.SHOP_SPORTS, item)
            # The phone number is only on the store page
            yield Request(response.urljoin(store["href"]), callback=self.parse_store, cb_kwargs={"item": item})

    def parse_opening_hours(self, hours: dict) -> OpeningHours:
        oh = OpeningHours()
        for day in DAYS_FULL:
            times = hours.get(day.lower()) or {}
            if not times.get("isOpen"):
                oh.set_closed(day)
            elif times["openFrom"] != times["openTo"]:  # "00:00:00" to "00:00:00" means no hours on file
                oh.add_range(day, times["openFrom"], times["openTo"], "%H:%M:%S")
        return oh

    def parse_store(self, response: Response, item: Feature) -> Iterable[Feature]:
        item["website"] = response.url
        item["phone"] = response.xpath('//a[starts-with(@href, "tel:")]/@href').get()
        yield item
