from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import set_closed
from locations.pipelines.address_clean_up import clean_address


class KrispyKremeUSSpider(Spider):
    name = "krispy_kreme_us"
    item_attributes = {"brand": "Krispy Kreme", "brand_wikidata": "Q1192805"}
    allowed_domains = ["api.krispykreme.com"]
    start_urls = [
        "https://api.krispykreme.com/shops/?latitude=41.1199&longitude=-74.1242&count=10000&shopFeatureFlags=0&includeGroceryStores=false&includeShops=true"
    ]

    def parse(self, response):
        for location in response.json():
            if location.get("isClosed"):
                continue

            item = DictParser.parse(location)
            item["ref"] = location["shopId"]
            if location.get("address2") == "Permanently Closed":
                item["street_address"] = location.get("address1")
                set_closed(item)
            else:
                item["street_address"] = clean_address([location.get("address1"), location.get("address2")])
            item["website"] = location.get("pagesUrl")
            item["facebook"] = location.get("facebookPageUrl")

            hours_text = " ".join(
                ["{}: {}".format(day_hours["key"], day_hours["value"]) for day_hours in location["hoursDineIn"]]
            )
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours_text)

            apply_yes_no(Extras.DELIVERY, item, location.get("canDeliver"), False)
            drive_thru = location["hoursDriveThru"]
            available = drive_thru[0]["key"] != "Not Available at this Location"
            apply_yes_no(Extras.DRIVE_THROUGH, item, available, False)
            if available:
                hours = OpeningHours()
                for period in drive_thru:
                    times = period["value"].replace("Open 24 Hours", "00:00-24:00")
                    hours.add_ranges_from_string(f"{period['key']}: {times}")
                item["extras"]["opening_hours:drive_through"] = hours.as_opening_hours()

            apply_category(Categories.FAST_FOOD, item)
            yield item
