import re
from typing import Any

import scrapy
from scrapy.http import JsonRequest
from scrapy.spiders import Spider

from locations.dict_parser import DictParser
from locations.hours import OpeningHours


class BrightHorizonsUSSpider(Spider):
    name = "bright_horizons_us"
    item_attributes = {
        "brand": "Bright Horizons",
        "brand_wikidata": "Q4967421",
    }
    start_urls = ["https://www.brighthorizons.com/daycare-centers"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: Any) -> Any:
        js_file_path = response.xpath('//*[contains(@src,"mfe/wc/unified-center-finder/")]/@src').get()
        yield scrapy.Request(url=js_file_path, callback=self.parse_token)

    def parse_token(self, response: Any) -> Any:
        token = re.search(r"http_header_subscription_value:\s*\"(.+?)\",", response.text)
        if token:
            yield JsonRequest(
                url="https://api.brighthorizons.com/CenterFinder/api/Centers",
                headers={
                    "CenterFinderProd-Key": token.group(1),
                    "api-version": "2.0",
                    "Content-Type": "application/json",
                },
                method="POST",
                data={
                    "Top": 2000,
                    "Skip": 0,
                    "DistanceValue": 2000000,
                    "Query": "210 Berkeley Street, Boston, MA, 02116",
                    "DistanceUnit": "mi",
                    "FilterCollection": {
                        "Filters": [
                            {"PropertyName": "providerId", "Operator": "eq", "Value": "1"},
                            {"PropertyName": "isViewableOnCenterLocator", "Operator": "eq", "Value": "true"},
                            {"PropertyName": "providerStatus", "Operator": "eq", "Value": "Active"},
                            {"PropertyName": "isOpenToCommunity", "Operator": "eq", "Value": "true"},
                        ]
                    },
                },
                callback=self.parse_centres,
            )

    def parse_centres(self, response: Any) -> Any:
        for centre in response.json().get("centers"):
            if centre.get("isViewableOnCenterLocator"):
                item = DictParser.parse(centre)
                item["ref"] = centre.get("entityId")
                item["website"] = centre.get("url")
                oh = OpeningHours()
                for day, time in centre.get("weeklySchedule").items():
                    open_time = time.get("openingTime")
                    close_time = time.get("closingTime")
                    if open_time:
                        oh.add_range(day, open_time, close_time, "%I:%M %p")
                    else:
                        oh.set_closed(day)
                item["opening_hours"] = oh
            yield item
