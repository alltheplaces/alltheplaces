from locations.categories import Categories, apply_category
from locations.storefinders.uberall import UberallSpider


class LturDESpider(UberallSpider):
    name = "ltur_de"
    item_attributes = {
        "brand_wikidata": "Q519040",
        "brand": "ltur",
    }
    key = "EcxuEjpLBEDd10z2vTkvABBLnX2sXD"

    def post_process_item(self, item, response, location):
        apply_category(Categories.SHOP_TRAVEL_AGENCY, item)
        yield item
