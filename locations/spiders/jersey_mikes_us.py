from typing import Any

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class JerseyMikesUSSpider(PlaywrightSpider):
    name = "jersey_mikes_us"
    item_attributes = {"brand": "Jersey Mike's Subs", "brand_wikidata": "Q6184897"}
    start_urls = ["https://bapi.prd.jerseymikes.com/api/v0/stores/subdivision"]
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS | {
        "USER_AGENT": BROWSER_DEFAULT,
        "CONCURRENT_REQUESTS": 1,
        "DOWNLOAD_DELAY": 7,
    }

    def parse(self, response: Response, **kwargs: Any) -> Any:

        for subdivision in response.json()["data"]["storeSubdivisionCounts"]:
            yield Request(
                url="https://bapi.prd.jerseymikes.com/api/v0/stores/bySubdivision?subdivisionCode={}&pageSize=1000&pageNumber=0".format(
                    subdivision["subdivisionCode"]
                ),
                headers={
                    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7"
                },
                callback=self.parse_locations,
            )

    def parse_locations(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["data"]["openStores"]:
            item = DictParser.parse(location)
            item["street_address"] = merge_address_lines(
                [location["address"].get("street1"), location["address"].get("street2")]
            )
            if "CLOSED - RELO" in item["street_address"]:
                continue
            # DictParser has no key for "subdivisionCode" ("US-WI").
            item["state"] = (location["address"].get("subdivisionCode") or "").removeprefix("US-") or None
            item["ref"] = location["number"]
            item["website"] = (
                "https://www.jerseymikes.com/{}/{}-{}".format(item["ref"], item["city"], item["state"])
                .replace(" ", "-")
                .lower()
            )

            item["opening_hours"] = OpeningHours()
            for day, times in location["standardHours"].items():
                item["opening_hours"].add_range(day, times["open"], times["close"])

            apply_category(Categories.FAST_FOOD, item)
            yield item
