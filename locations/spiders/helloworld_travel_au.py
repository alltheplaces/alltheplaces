from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class HelloworldTravelAUSpider(JSONBlobSpider):
    name = "helloworld_travel_au"
    item_attributes = {"brand": "Helloworld Travel", "brand_wikidata": "Q48772712"}
    start_urls = [
        "https://www.helloworld.com.au/.rest/agent/v1/proximitySearch?latlng=-25.27,133.78&distanceKm=10000&excludedID=undefined"
    ]
    locations_key = "agents"

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        # Associates are independent agencies in the Helloworld network, not Helloworld Travel shops
        if feature["agentType"] != "Branded" or feature.get("homeBasedAgent"):
            return
        # Closed or merged shops explain this in place of their street address
        if feature["addressLine3"].startswith("Operating out of") or "closed" in feature["addressLine3"]:
            return

        item["ref"] = feature["crmAgencyId"]
        item["branch"] = feature["headerName"]
        item.pop("name")
        item["street_address"] = merge_address_lines(
            [feature.get("addressLine2"), feature.get("addressLine1"), feature["addressLine3"]]
        )
        item["city"] = feature["suburb"].title()
        item["email"] = feature["emailAddress"]
        item["website"] = feature.get("urlKey") or f"https://www.helloworld.com.au/store{feature['jcr:path']}"

        item["opening_hours"] = OpeningHours()
        for weekday, day in feature["openingHours"].items():
            if not isinstance(day, dict):
                continue
            if day.get("openHour") and day.get("closeHour"):
                # Times look like "0900 AM", "500 PM" or "1730 PM", so read the hour as 24-hour when it's over 12
                times = []
                for time in (day["openHour"], day["closeHour"]):
                    time = time.replace(" ", "")
                    hour, minute = int(time[:-4]), time[-4:-2]
                    if time.endswith("PM") and hour < 12:
                        hour += 12
                    times.append(f"{hour}:{minute}")
                item["opening_hours"].add_range(weekday, *times)
            elif day.get("extraText", "").strip().lower() == "closed":
                item["opening_hours"].set_closed(weekday)

        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        yield item
