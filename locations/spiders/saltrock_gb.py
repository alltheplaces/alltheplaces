from locations.categories import Extras, apply_yes_no
from locations.hours import OpeningHours
from locations.items import Feature
from locations.storefinders.stockist import StockistSpider


class SaltrockGBSpider(StockistSpider):
    name = "saltrock_gb"
    item_attributes = {"brand": "Saltrock", "brand_wikidata": "Q7406195"}
    key = "u24162"

    def parse_item(self, item: Feature, location: dict):
        item["branch"] = item.pop("name")
        if hours := location["description"]:
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours)
        for field in location["custom_fields"]:
            if field["name"] == "Dog Friendly":
                apply_yes_no(Extras.DOG, item, field["value"] == "Yes", apply_positive_only=False)
        yield item
