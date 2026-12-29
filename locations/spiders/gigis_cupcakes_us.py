from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.storefinders.easy_locator import EasyLocatorSpider


class GigisCupcakesUSSpider(EasyLocatorSpider):
    name = "gigis_cupcakes_us"
    item_attributes = {"brand": "Gigi's Cupcakes"}
    api_brand_name = "gigiscupcakesusa"

    def parse_item(self, item, location):
        item["opening_hours"] = OpeningHours()
        item["opening_hours"].add_ranges_from_string(location["properties"]["additional_info"])
        apply_category(Categories.SHOP_BAKERY, item)
        yield item
