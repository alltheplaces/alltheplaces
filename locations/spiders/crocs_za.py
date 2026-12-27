import re

from locations.hours import OpeningHours
from locations.spiders.crocs_eu import CrocsEUSpider
from locations.storefinders.stockist import StockistSpider


class CrocsZASpider(StockistSpider):
    name = "crocs_za"
    item_attributes = CrocsEUSpider.item_attributes
    key = "u7310"

    def parse_item(self, item, location, **kwargs):
        for f in location["filters"]:
            if f["name"] == "Crocs Stockist":
                return None
        for field in location["custom_fields"]:
            if field["name"] == "Hours":
                item["opening_hours"] = OpeningHours()
                hours = field["value"].replace(" & Public Holidays", "")
                hours = re.sub(r" & Saturday: (.+)", r": \1; Saturday: \1", hours)
                item["opening_hours"].add_ranges_from_string(hours)
        yield item
