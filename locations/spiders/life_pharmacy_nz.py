from locations.categories import Extras, apply_yes_no
from locations.storefinders.stockist import StockistSpider


class LifePharmacyNZSpider(StockistSpider):
    name = "life_pharmacy_nz"
    key = "u22846"
    item_attributes = {"brand": "Life Pharmacy", "brand_wikidata": "Q7180825"}

    def parse_item(self, item, location):
        item["branch"] = item.pop("name").removeprefix("Life Pharmacy ")
        for field in location["custom_fields"]:
            if field["name"] == "View Store":
                item["website"] = field["value"]
            elif field["name"] == "Shop on Uber Eats":
                apply_yes_no(Extras.DELIVERY, item, True)
        yield item
