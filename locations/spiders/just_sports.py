from locations.hours import OpeningHours
from locations.storefinders.stockist import StockistSpider


class JustSportsSpider(StockistSpider):
    name = "just_sports"
    item_attributes = {
        "brand_wikidata": "Q110677242",
        "brand": "Just Sports",
    }
    key = "u12231"

    def parse_item(self, item, location):
        hours = location["description"].partition("SPECIAL HOURS")[0]
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(hours.replace("Friday & Saturday", "Friday - Saturday"))
        yield item
