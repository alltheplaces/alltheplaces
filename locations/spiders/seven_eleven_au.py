import scrapy

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS, OpeningHours
from locations.pipelines.address_clean_up import clean_address

SEVEN_ELEVEN_SHARED_ATTRIBUTES = {"brand": "7-Eleven", "brand_wikidata": "Q259340"}


class SevenElevenAUSpider(scrapy.Spider):
    name = "seven_eleven_au"
    item_attributes = SEVEN_ELEVEN_SHARED_ATTRIBUTES
    start_urls = ["https://www.7eleven.com.au/storelocator-retail/mulesoft/stores"]

    def parse(self, response, **kwargs):
        for location in response.json()["stores"]:
            location["address"]["street_address"] = clean_address(
                [location["address"].pop("address1"), location["address"].pop("address2")]
            )
            location["address"]["country_code"] = location["region"]["countryId"]
            item = DictParser.parse(location)

            item["branch"] = item.pop("name")
            item["lat"], item["lon"] = location["location"]

            item["opening_hours"] = OpeningHours()
            for rule in location["openingHours"]:
                item["opening_hours"].add_range(
                    DAYS[rule["day_of_week"] - 1], rule["start_time"], rule["end_time"], time_format="%I:%M %p"
                )

            apply_yes_no(Extras.ATM, item, location["atm"])
            apply_yes_no(Extras.CAR_WASH, item, "Carwash" in location["features"])

            if location["isFuelStore"]:
                apply_category(Categories.FUEL_STATION, item)
                apply_yes_no(Fuel.DIESEL, item, "Diesel" in location["fuelOptions"])
                apply_yes_no(Fuel.E10, item, "E10" in location["fuelOptions"])
                apply_yes_no(Fuel.LPG, item, "LPG" in location["fuelOptions"])
                apply_yes_no(Fuel.OCTANE_98, item, "PULP98" in location["fuelOptions"])
                apply_yes_no(Fuel.GASOLINE, item, "ULP" in location["fuelOptions"])
            else:
                apply_category(Categories.SHOP_CONVENIENCE, item)

            yield item
