import re
from datetime import datetime

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import set_planned, set_temporarily_closed
from locations.storefinders.yext_answers import YextAnswersSpider


class TropicalSmoothieCafeUSSpider(YextAnswersSpider):
    name = "tropical_smoothie_cafe_us"
    item_attributes = {"brand": "Tropical Smoothie Cafe", "brand_wikidata": "Q7845817"}
    api_key = "e00ed8254f827f6c73044941473bb9e9"
    experience_key = "answers"
    environment = "STAGING"
    feature_type = "restaurants"

    def parse_item(self, location, item):
        if email := location.get("c_franchiseeEmail"):
            item["email"] = re.sub(r"[;,].*", "", email)
        if amenities := location.get("c_locationPageServices"):
            apply_yes_no(Extras.WIFI, item, "Wifi" in amenities, False)
        if item["name"].endswith(" - Temp Closed"):
            item["name"] = item["name"].removesuffix(" - Temp Closed")
            set_temporarily_closed(item)
        if open_date := location.get("c_openDate"):
            open_date = datetime.strptime(open_date, "%Y-%m-%d")
            if open_date > datetime.now():
                set_planned(item, open_date)
        apply_category(Categories.FAST_FOOD, item)
        yield item
