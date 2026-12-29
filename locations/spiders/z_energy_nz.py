import json
import re

from scrapy import Spider

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.items import set_temporarily_closed


class ZEnergyNZSpider(Spider):
    name = "z_energy_nz"
    custom_settings = {"ROBOTSTXT_OBEY": False}
    start_urls = [
        "https://www.z.co.nz/find-a-station",
        "https://www.caltex.co.nz/find-a-station",
        "https://www.ugoselfserve.co.nz/find-ugo/",
    ]
    BRANDS = {
        "z": {"brand": "Z", "brand_wikidata": "Q8063337"},
        "caltex": {"brand": "Caltex", "brand_wikidata": "Q277470"},
        "ugoselfserve": {"brand": "U-Go", "brand_wikidata": "Q135112888"},
    }

    def parse(self, response, **kwargs):
        for location in json.loads(
            response.xpath('//script[contains(text(), "stations")]/text()').re_first(r"({\"stations\":.+});")
        )["stations"]:
            if location["closed_message"]:
                # usually means a location that hasn't opened up yet or has temporarily closed
                continue
            item = DictParser.parse(location)
            if brand := self.BRANDS.get(response.url.split(".")[1]):
                item.update(brand)
                item["branch"] = item.pop("name").removeprefix("Z ").removeprefix("Caltex ").removeprefix("U-GO ")
            else:
                self.logger.error("Unknown brand: {}".format(response.url))

            item["street_address"] = location["location"]["address"]
            item["city"] = location["location"]["city"]
            item["state"] = location["location"]["region"]
            item["postcode"] = location["location"]["postcode"]
            item["ref"] = location["uuid"]
            item["website"] = response.urljoin(location["link"])
            if item.get("branch", "").endswith(" (temporarily closed)"):
                item["branch"] = item["branch"].removesuffix(" (temporarily closed)")
                set_temporarily_closed(item)
            else:
                item["opening_hours"] = self.parse_opening_hours(location["opening_hours"])

            if location["type_slug"] == "airstop":
                apply_category(Categories.AIRCRAFT_FUELLING_STATION, item)
            elif location["type_slug"] == "ev-charging":
                apply_category(Categories.CHARGING_STATION, item)
            elif location["type_slug"] == "service-station":
                apply_category(Categories.FUEL_STATION, item)
            elif location["type_slug"] == "truck-stop":
                apply_category(Categories.FUEL_STATION, item)
                apply_yes_no("hgv=only", item, True)

            apply_yes_no(Fuel.DIESEL, item, any("Diesel" in s["name"] for s in location["fuels"]))
            apply_yes_no(
                Fuel.OCTANE_91,
                item,
                any("Z91" in s["name"] for s in location["fuels"])
                or any("Regular" in s["name"] for s in location["fuels"]),
            )
            apply_yes_no(Fuel.OCTANE_95, item, any("Premium" in s["name"] for s in location["fuels"]))
            apply_yes_no(Fuel.ADBLUE, item, any("AdBlue" in s["name"] for s in location["services"]))
            apply_yes_no(Fuel.ELECTRIC, item, any("evcharging" == s["code"] for s in location["services"]))
            apply_yes_no(Fuel.LPG, item, any("LPG" in s["name"] for s in location["services"]))

            apply_yes_no(Extras.TOILETS, item, any("Bathrooms" in s["name"] for s in location["services"]))
            apply_yes_no(Extras.CAR_WASH, item, any("wash" in s["name"] for s in location["services"]))
            apply_yes_no(Extras.ATM, item, any("ATM" in s["name"] for s in location["services"]))

            if (postcode := item.pop("postcode", None)) and str(postcode) != "0":
                item["postcode"] = str(postcode).zfill(4)

            yield item

    def parse_opening_hours(self, business_hours: list) -> OpeningHours:
        _r = re.compile(r"^(\d\d?)(:\d\d)?(am|pm) ?- ?(\d\d?)(:\d\d)?(am|pm)$")
        oh = OpeningHours()
        for rule in business_hours:
            if "open 24 hours" in rule["hours"].lower():
                oh.add_range(rule["day"], "00:00", "24:00")
            elif m := _r.match(
                rule["hours"].replace("7.30:00am", "7:30am").replace(".", ":").replace("–", "-").strip()
            ):
                oh.add_range(
                    rule["day"],
                    "{}{}{}".format(m.group(1), m.group(2) or ":00", m.group(3)),
                    "{}{}{}".format(m.group(4), m.group(5) or ":00", m.group(6)),
                    time_format="%I:%M%p",
                )
            else:
                self.logger.error("Error parsing opening hours: {}".format(rule))
        return oh
