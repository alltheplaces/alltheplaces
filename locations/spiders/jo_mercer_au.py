import re

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.storefinders.stockist import StockistSpider


class JoMercerAUSpider(StockistSpider):
    name = "jo_mercer_au"
    item_attributes = {"brand": "Jo Mercer", "brand_wikidata": "Q117961451"}
    key = "u3640"

    def parse_item(self, item, location):
        item.pop("email")
        hours = re.sub(r"(?m)^([A-Za-z]+) *[-:] *(?=\d)", r"\1 ", location["description"])
        item["opening_hours"] = OpeningHours()
        for line in hours.splitlines():
            if re.match(r"^[A-Za-z]+ \d{1,2}:\d{2}", line):
                item["opening_hours"].add_ranges_from_string(line)
        apply_category(Categories.SHOP_SHOES, item)
        yield item
