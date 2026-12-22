from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.react_server_components import parse_rsc


class SchoonenbergNLSpider(JSONBlobSpider):
    name = "schoonenberg_nl"
    item_attributes = {"brand": "Schoonenberg", "brand_wikidata": "Q109186345"}
    start_urls = ["https://www.schoonenberg.nl/winkels/"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        rsc = "".join(chunk for _, chunk in (chompjs.parse_js_object(script) for script in scripts)).encode()
        return list(DictParser.get_nested_key(dict(parse_rsc(rsc)), "stores").values())

    def pre_process_data(self, location: dict) -> None:
        location.update(location.pop("coordinate"))
        location["street_address"] = ", ".join(
            filter(None, [location.pop("addressLine1"), location.pop("addressLine2")])
        )
        location["state"] = location.pop("region")

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        branch = item.pop("name").removeprefix("Schoonenberg").strip(" ()")
        # "World of Hearing" is a store format shared by several stores, not a branch
        item["branch"] = branch if branch not in ("", "World of Hearing") else None
        item["opening_hours"] = self.parse_opening_hours(location["hours"])
        apply_category(Categories.SHOP_HEARING_AIDS, item)
        yield item

    @staticmethod
    def parse_opening_hours(hours: list[dict]) -> OpeningHours:
        oh = OpeningHours()
        for rule in hours:
            if rule["isClosed"]:
                oh.set_closed(rule["day"])
            else:
                for interval in rule["openIntervals"]:
                    oh.add_range(rule["day"], interval["start"], interval["end"])
        return oh
