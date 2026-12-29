from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.storefinders.stockist import StockistSpider


class WoodsCoffeeUSSpider(StockistSpider):
    name = "woods_coffee_us"
    item_attributes = {"name": "Woods Coffee", "brand": "Woods Coffee", "brand_wikidata": "Q8033255"}
    key = "u11293"

    def parse_item(self, item, location):
        name = (item.pop("name", None) or "").removesuffix(" - NOW OPEN!")
        item["branch"] = name.removesuffix(" - Woods Coffee") or None
        if description := location.get("description"):
            hours_string = description.upper().replace("DAILY", "MON-SUN").replace("\n", " ")
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_ranges_from_string(hours_string)
        apply_category(Categories.COFFEE_SHOP, item)
        yield item
