import json
from typing import Iterable
from urllib.parse import parse_qs, urlparse

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.agile_store_locator import AgileStoreLocatorSpider
from locations.user_agents import BROWSER_DEFAULT


class PokeHouseSpider(AgileStoreLocatorSpider):
    name = "poke_house"
    item_attributes = {"brand": "Poke House", "brand_wikidata": "Q123399421"}
    allowed_domains = ["poke-house.com"]
    drop_attributes = {"website"}
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT}

    def pre_process_data(self, feature: dict) -> None:
        if set(json.loads(feature["open_hours"]).values()) == {"0"}:
            feature["open_hours"] = ""

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item.pop("name").removeprefix("Poke House").strip("- ")
        if place_id := parse_qs(urlparse(feature["website"]).query).get("query_place_id"):
            item["extras"]["ref:google:place_id"] = place_id[0]
        apply_category(Categories.FAST_FOOD, item)
        yield item
