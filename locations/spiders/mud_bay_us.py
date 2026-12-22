from typing import Any, Iterable

from scrapy import Selector
from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_EN, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MudBayUSSpider(JSONBlobSpider):
    name = "mud_bay_us"
    item_attributes = {"brand": "Mud Bay", "brand_wikidata": "Q30324179"}
    allowed_domains = ["www.mudbay.com"]
    start_urls = [
        "https://www.mudbay.com/on/demandware.store/Sites-MudBay-Site/default/Stores-FindStores?showMap=true&radius=2000&lat=46.5&long=-120.5"
    ]
    locations_key = "stores"
    name_is_branch = True
    drop_attributes = {"email"}

    def post_process_item(
        self, item: Feature, response: TextResponse, location: dict, **kwargs: Any
    ) -> Iterable[Feature]:
        item["website"] = (
            "https://www.mudbay.com/on/demandware.store/Sites-MudBay-Site/default/Stores-StoreDetails?storeID={}".format(
                location["ID"]
            )
        )

        item["opening_hours"] = OpeningHours()
        for line in Selector(text=location["storeHours"]).xpath("//p//text()").getall():
            line = line.strip()
            if "Holiday Hours" in line:
                break
            if not line or ":" not in line:
                continue
            day_name, times = line.split(":", 1)
            day = sanitise_day(day_name, DAYS_EN)
            if not day:
                continue
            if times.strip().lower() == "closed":
                item["opening_hours"].set_closed(day)
            else:
                open_time, close_time = times.split(" - ")
                item["opening_hours"].add_range(day, open_time.strip(), close_time.strip(), time_format="%I:%M %p")

        apply_category(Categories.SHOP_PET, item)

        yield item
