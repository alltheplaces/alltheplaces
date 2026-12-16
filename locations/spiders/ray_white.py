from typing import AsyncIterator

from scrapy import Request, Spider
from scrapy.http import JsonRequest

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.pipelines.address_clean_up import merge_address_lines
from locations.structured_data_spider import clean_facebook, clean_instagram, clean_twitter
from locations.user_agents import BROWSER_DEFAULT
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS


class RayWhiteSpider(PlaywrightSpider):
    name = "ray_white"
    item_attributes = {"brand": "Ray White", "brand_wikidata": "Q81077729"}
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS

    async def start(self) -> AsyncIterator[Request]:
        yield JsonRequest(
            url="https://www.raywhite.com/api/rw/organisations",
            data={"from": 0, "size": 1000, "subType": ["Rural", "Residential"]},
            headers={
                "user-agent": BROWSER_DEFAULT,
                "content-type": "application/json",
            },
        )

    def parse(self, response):
        for location in response.json()["data"]:
            if location["value"]["status"] != "Active" or not location["value"].get("address"):
                continue
            item = DictParser.parse(location["value"])
            item["street_address"] = merge_address_lines([item.pop("housenumber"), item.pop("street")])
            item["housenumber"] = location["value"]["address"].get("unitNumber")
            apply_category(Categories.OFFICE_ESTATE_AGENT, item)
            if location["value"]["address"].get("location"):
                item["lat"] = location["value"]["address"].get("location").get("lat")
                item["lon"] = location["value"]["address"].get("location").get("lon")

            if web_link := location["value"]["userName"]:

                item["website"] = f"https://www.raywhite.co.nz/office/{web_link}?type=selling"

            for phone_number in location["value"].get("phones", []):
                if phone_number["typeCode"] == "FIX":  # Fixed phone number
                    item["phone"] = phone_number["internationalizedNumber"]
                    break
            if location["value"].get("profile"):
                for social_account in location["value"]["profile"].get("socialLinks", []):
                    if social_account["type"] == "Facebook":
                        item["facebook"] = clean_facebook(social_account["link"])
                    elif social_account["type"] == "Instagram":
                        item["extras"]["contact:instagram"] = clean_instagram(social_account["link"])
                    elif social_account["type"] == "Twitter":
                        item["twitter"] = clean_twitter(social_account["link"])
                for photo in location["value"]["profile"].get("photos", []):
                    if photo["typeCode"] == "OPEXT":  # Exterior photo
                        item["image"] = photo["fileName"]
                        break
            yield item
