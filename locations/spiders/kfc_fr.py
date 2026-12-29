import chompjs
import scrapy

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.items import set_closed
from locations.spiders.kfc_us import KFC_SHARED_ATTRIBUTES
from locations.user_agents import FIREFOX_LATEST


class KfcFRSpider(scrapy.Spider):
    name = "kfc_fr"
    item_attributes = KFC_SHARED_ATTRIBUTES
    start_urls = ["https://api.kfc.fr/stores/allStores"]
    custom_settings = {"ROBOTSTXT_OBEY": False, "USER_AGENT": FIREFOX_LATEST}
    requires_proxy = True

    def parse(self, response, **kwargs):
        for location in chompjs.parse_js_object(response.text):
            item = DictParser.parse(location)
            item["branch"] = item.pop("name").removeprefix("KFC ")
            item["website"] = "https://www.kfc.fr/nos-restaurants/{}".format(location["url"])
            item["extras"]["ref:google:place_id"] = location["placeId"]

            apply_yes_no(Extras.DELIVERY, item, "delivery" in location["dispositions"])
            apply_yes_no(Extras.TAKEAWAY, item, "pickup" in location["dispositions"])
            apply_yes_no(Extras.INDOOR_SEATING, item, "dinein" in location["dispositions"])
            apply_yes_no(Extras.DRIVE_THROUGH, item, location["services"]["serviceRestauration"]["drivethru"])
            apply_yes_no(Extras.WIFI, item, location["services"]["serviceSurPlace"]["freewifi"])

            if location["status"] == "SHUTDOWN":
                set_closed(item)
            else:
                item["opening_hours"] = self.parse_hours(location["operatingHours"])
                item["extras"]["opening_hours:drive_through"] = self.parse_hours(
                    location["driveThruOperatingHours"]
                ).as_opening_hours()

            apply_category(Categories.FAST_FOOD, item)
            yield item

    def parse_hours(self, hours: list) -> OpeningHours:
        opening_hours = OpeningHours()
        for rule in hours:
            day = DAYS[rule["dayOfWeek"] - 1]
            opening_hours.add_range(
                day, rule["start"], rule["end"], time_format="%H:%M" if len(rule["end"]) == 5 else "%H:%M:%S"
            )
        return opening_hours
