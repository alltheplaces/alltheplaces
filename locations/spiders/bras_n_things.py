from locations.categories import Categories, apply_category
from locations.items import set_temporarily_closed
from locations.storefinders.limesharp_store_locator import LimesharpStoreLocatorSpider


class BrasNThingsSpider(LimesharpStoreLocatorSpider):
    name = "bras_n_things"
    item_attributes = {"name": "Bras N Things", "brand": "Bras N Things", "brand_wikidata": "Q120669960"}
    allowed_domains = [
        # All of these allowed domains return the same store data.
        "www.brasnthings.com",
        # "www.brasnthings.co.nz",
        # "www.brasnthings.co.za",
    ]

    def parse_item(self, item, location):
        if not location["address"] and location["latitude"] == location["longitude"] == "0":
            return
        item["lat"] = location["latitude"].replace(",", ".")
        apply_category(Categories.SHOP_CLOTHES, item)
        if item["name"].endswith(" (TEMPORARILY CLOSED)"):
            item["name"] = item["name"].removesuffix(" (TEMPORARILY CLOSED)")
            set_temporarily_closed(item)
        item["branch"] = item.pop("name").removeprefix("BNT ")
        if postcode := item.get("postcode"):
            item["postcode"] = str(postcode).zfill(4)
        yield item
