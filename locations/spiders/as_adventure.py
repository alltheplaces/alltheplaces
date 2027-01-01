import json
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class AsAdventureSpider(Spider):
    name = "as_adventure"
    item_attributes = {"brand": "A.S.Adventure", "brand_wikidata": "Q1815008"}
    start_urls = ["https://www.asadventure.com/en/stores.html"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        script = response.xpath('//script[@data-hono-key="AEMScenes_StoreLocator"]/text()').get()
        data = json.loads(script.strip().removeprefix("<!--").removesuffix("-->"))
        stores = {store["code"]: store for store in data["props"]["storeInformation"]}

        for store in stores.values():
            item = Feature()
            item["ref"] = str(store["code"])
            item["branch"] = store["storeName"].strip()
            item["lat"] = store["geographic"]["latitude"]
            item["lon"] = store["geographic"]["longitude"]
            item["phone"] = store["phoneNumber"]
            item["website"] = f"https://www.asadventure.com/en/{store['relativeStorePagePath']}.html"
            address = store["address"]
            item["street_address"] = merge_address_lines(
                [" ".join(part for part in [address["street"], address["number"]] if part), address["bus"]]
            )
            item["city"] = address["city"]
            item["postcode"] = address["zipCode"]
            item["country"] = address["country"]

            oh = OpeningHours()
            for entry in store["scheduleEntries"]:
                if entry["isExceptional"]:
                    continue
                day = entry["day"].capitalize()
                if entry["closed"]:
                    oh.set_closed(day)
                else:
                    oh.add_range(day, entry["openingHour"], entry["closingHour"], "%H:%M")
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_OUTDOOR, item)

            yield item
