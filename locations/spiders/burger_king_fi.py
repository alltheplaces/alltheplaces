from scrapy import Spider

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.hours import DAYS_EN, OpeningHours
from locations.spiders.burger_king import BURGER_KING_SHARED_ATTRIBUTES

FEATURES_MAPPING = {
    "bk_delivery": Extras.DELIVERY,
    "drive_through": Extras.DRIVE_THROUGH,
    "take_away": Extras.TAKEAWAY,
    "eat_in": Extras.INDOOR_SEATING,
}


class BurgerKingFISpider(Spider):
    name = "burger_king_fi"
    allowed_domains = ["burgerking.fi"]
    item_attributes = BURGER_KING_SHARED_ATTRIBUTES
    start_urls = ["https://burgerking.fi/wp-json/v2/restaurants"]

    def parse(self, response):
        for poi in response.json():
            poi["street_address"] = poi.pop("address")
            item = DictParser.parse(poi)
            item["ref"] = item.pop("name")
            item["branch"] = item["ref"].removeprefix("\ufeff").removeprefix("Burger King ")
            # 'features' might be an empty list or filled dict
            if features := poi.get("features"):
                for feature, value in features.items():
                    if tags := FEATURES_MAPPING.get(feature):
                        apply_yes_no(tags, item, value, True)
            hours = OpeningHours()
            drive_through = OpeningHours()
            for day, interval in poi["visiting_hours"].items():
                weekday = DAYS_EN.get(day.removeprefix("dt_").capitalize())
                if weekday and interval:
                    schedule = drive_through if day.startswith("dt_") else hours
                    schedule.add_range(weekday, *interval.strip().split("-"))
            item["opening_hours"] = hours
            if drive_through_hours := drive_through.as_opening_hours():
                item["extras"]["opening_hours:drive_through"] = drive_through_hours
            apply_category(Categories.FAST_FOOD, item)
            yield item
