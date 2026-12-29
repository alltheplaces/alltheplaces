from locations.items import set_planned
from locations.storefinders.storerocket import StoreRocketSpider


class SoapyNobleUSSpider(StoreRocketSpider):
    name = "soapy_noble_us"
    item_attributes = {"brand": "Soapy Noble", "brand_wikidata": "Q117237115"}
    storerocket_id = "vo8xZwy4gn"

    def parse_item(self, item, location):
        if item["name"].endswith(" – Coming Soon!"):
            item["name"] = item["name"].removesuffix(" – Coming Soon!")
            set_planned(item)
        yield item
