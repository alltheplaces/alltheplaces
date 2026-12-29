import re
from typing import Iterable

from locations.hours import DAYS_PL, OpeningHours
from locations.items import Feature
from locations.storefinders.wp_go_maps import WpGoMapsSpider


class GrycanPLSpider(WpGoMapsSpider):
    name = "grycan_pl"
    item_attributes = {"brand": "Grycan", "brand_wikidata": "Q97372889"}
    allowed_domains = ["grycan.pl"]

    def post_process_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        custom_field_data = location["custom_field_data"]

        if custom_field_data == []:
            yield item
            return

        if "Telefon" in custom_field_data.keys():
            item["phone"] = custom_field_data["Telefon"]

        if "Kod pocztowy" in custom_field_data.keys():
            item["postcode"] = custom_field_data["Kod pocztowy"]

        if "Ulica" in custom_field_data.keys():
            item["street_address"] = custom_field_data["Ulica"]

        if "Miasto" in custom_field_data.keys():
            item["city"] = custom_field_data["Miasto"]

        if "Województwo" in custom_field_data.keys():
            item["state"] = custom_field_data["Województwo"]

        item["opening_hours"] = self.parse_opening_hours(custom_field_data)
        item.pop("name", None)
        yield item

    def parse_opening_hours(self, custom_field_data) -> OpeningHours:
        oh = OpeningHours()
        for key, hours in custom_field_data.items():
            if key.startswith("Godziny otwarcia w"):
                day = DAYS_PL[key.split()[-1]]
                if hours == "nieczynne":
                    oh.set_closed(day)
                elif hours:
                    opens, closes = re.split(r"\s*[|–-]\s*", hours.strip())
                    oh.add_range(day, opens, closes, time_format=["%H:%M:%S", "%H:%M", "%H"])
        return oh
