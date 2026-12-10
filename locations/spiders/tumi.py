from typing import AsyncIterator, Iterable

from scrapy import Request
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class TumiSpider(JSONBlobSpider):
    name = "tumi"
    item_attributes = {"brand": "Tumi", "brand_wikidata": "Q4465402"}
    locations_key = "stores"
    name_is_branch = True
    custom_settings = {"ROBOTSTXT_OBEY": False}

    async def start(self) -> AsyncIterator[Request]:
        for country in [
            "AT",
            "BE",
            "CA",
            "CH",
            "DE",
            "DK",
            "ES",
            "FI",
            "FR",
            "GB",
            "GR",
            "HU",
            "IL",
            "IT",
            "JP",
            "KZ",
            "NL",
            "NO",
            "PL",
            "PR",
            "PT",
            "RO",
            "SE",
            "TR",
            "US",
            "ZA",
        ]:
            yield Request(
                url=f"https://eu.tumi.com/on/demandware.store/Sites-tumi-Site/en_GB/Stores-GetStoreLocations?country={country}"
            )

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["storeType"] not in ("brandstore", "outlet") or "Closed" in feature["name"]:
            return
        if item["branch"] in ("TUMI Store", "TUMI Outlet Store", "Tumi Outlet Store", "TUMI Outl", "T"):
            if feature.get("address2"):
                item["street_address"] = feature["address2"]
                item["branch"] = feature["address1"]
            else:
                item["branch"] = None
        else:
            for prefix in (
                "TUMI Store - ",
                "TUMI Store  - ",
                "TUMI Store- ",
                "TUMI Outlet Store - ",
                "TUMI Outlet Store  - ",
                "TUMI Outlet Store- ",
                "Tumi Outlet Store - ",
                "TUMI Airport - ",
                "TUMI Outlet - ",
                "TUMI - ",
            ):
                item["branch"] = item["branch"].removeprefix(prefix)
        if item.get("city") and item["city"].isdigit():
            item["city"], item["postcode"] = item.get("postcode"), item["city"]
        item["website"] = f"https://eu.tumi.com/store-detail/?StoreID={feature['ID']}"
        if hours := feature.get("openingHours"):
            item["opening_hours"] = oh = OpeningHours()
            for entry in hours:
                days = entry["label"].split(" - ")
                if len(days) == 2:
                    days = DAYS[DAYS_FULL.index(days[0]) : DAYS_FULL.index(days[1]) + 1]
                else:
                    days = [DAYS[DAYS_FULL.index(days[0])]]
                for period in entry["hours"].split(" & "):
                    open_time, close_time = period.split("-")
                    oh.add_days_range(days, open_time, close_time)
        apply_category(Categories.SHOP_BAG, item)
        yield item
