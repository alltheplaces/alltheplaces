from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.storefinders.elfsight import ElfsightSpider


class RabbaCASpider(ElfsightSpider):
    name = "rabba_ca"
    item_attributes = {"brand": "Rabba", "brand_wikidata": "Q109659398"}
    host = "core.service.elfsight.com"
    shop = "https://rabba.com/locations/"
    api_key = "3df8be4a-1f05-46f7-86b4-f9dd7e4f717a"

    def post_process_item(self, item, response, location):
        item["name"] = location.get("infoTitle")
        if "24 HOURS" in location.get("infoWorkingHours").upper():
            item["opening_hours"] = OpeningHours()
            item["opening_hours"].add_days_range(DAYS, "00:00", "23:59")
            apply_category(Categories.SHOP_SUPERMARKET, item)
            yield item
