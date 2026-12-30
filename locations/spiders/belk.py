import re

import scrapy

from locations.dict_parser import DictParser
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.user_agents import BROWSER_DEFAULT


class BelkSpider(PlaywrightSpider):
    name = "belk"
    item_attributes = {"brand": "Belk", "brand_wikidata": "Q127428"}
    start_urls = ["https://www.belk.com/stores/"]
    custom_settings = {"USER_AGENT": BROWSER_DEFAULT} | DEFAULT_PLAYWRIGHT_SETTINGS

    def parse(self, response):
        src_link = response.xpath('//*[contains(@src,"/_next/static/chunks/")][48]/@src').get()
        yield scrapy.Request(response.urljoin(src_link), callback=self.parse_states)

    def parse_states(self, response):
        for state_code in re.findall(r'value:"([^"]+)"', response.text):
            yield scrapy.FormRequest(
                url="https://www.belk.com/stores-near-you",
                formdata={
                    "dwfrm_storelocator_countryCode": "US",
                    "dwfrm_storelocator_distanceUnit": "mi",
                    "dwfrm_storelocator_postalCode": "",
                    "dwfrm_storelocator_state": f"{state_code}",
                    "dwfrm_storelocator_findbystate": "Search",
                },
                callback=self.parse_details,
            )

    def parse_details(self, response):
        for store in response.json().get("stores"):
            item = DictParser.parse(store)
            item["branch"] = item.pop("name")
            item["website"] = f'https://www.belk.com{store["storeDetailUrl"]}'
            yield scrapy.Request(
                url=item["website"],
                callback=self.parse_lat_lon,
                meta={"item": item},
            )

    def parse_lat_lon(self, response):
        item = response.meta["item"]
        if lat_lon := re.search(r"q=(\d+\.\d+),(-?\d+\.\d+)", response.text):
            item["lat"] = lat_lon.group(1)
            item["lon"] = lat_lon.group(2)
        yield item
