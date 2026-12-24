from typing import AsyncIterator

from scrapy import Spider
from scrapy.http import JsonRequest

from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class CrownDecoratingCentresGBSpider(Spider):
    name = "crown_decorating_centres_gb"
    item_attributes = {"brand": "Crown", "brand_wikidata": "Q122839963"}
    allowed_domains = ["www.crowndecoratingcentres.co.uk"]
    start_urls = ["https://www.crowndecoratingcentres.co.uk/api/sitecore/crowndecorating/stores/search"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[JsonRequest]:
        for url in self.start_urls:
            yield JsonRequest(url)

    def parse(self, response):
        for location in response.json()["Stockists"]:
            item = DictParser.parse(location)
            if location.get("Country") == "NI":
                item["country"] = "GB"
            item["ref"] = location["StoreCode"]
            item.pop("name", None)
            item["street_address"] = merge_address_lines(
                map(str.strip, [location.get("Address1"), location.get("Address2")])
            )
            item["website"] = "https://www.crowndecoratingcentres.co.uk" + location["Url"]
            hours_string = ""
            for day_hours in location["StockistBusinessHours"]:
                if day_hours["OpenTime"] == day_hours["CloseTime"]:
                    continue
                hours_string = "{} {}: {} - {}".format(
                    hours_string, day_hours["DayOfWeek"], day_hours["OpenTime"], day_hours["CloseTime"]
                )
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours_string)
            yield item
