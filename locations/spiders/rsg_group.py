from locations.categories import Categories, apply_category
from locations.items import set_planned, set_temporarily_closed
from locations.storefinders.woosmap import WoosmapSpider


class RsgGroupSpider(WoosmapSpider):
    name = "rsg_group"
    key = "woos-3cb8caa3-ad4d-3e7b-b7d6-221a7b72398d&stores_by_page=300"
    origin = "https://www.mcfit.com"

    JOHN_REED = {"brand": "JOHN REED Fitness", "brand_wikidata": "Q106434148"}
    MC_FIT = {"brand": "McFit", "brand_wikidata": "Q871302"}
    HIGH_5 = {"brand": "High5", "brand_wikidata": "Q116183459"}

    BRANDS = {
        "JR": JOHN_REED,
        "JOHN REED Fitness": JOHN_REED,
        "McFIT": MC_FIT,
        "Palestra McFIT": MC_FIT,
        "H5": HIGH_5,
    }

    def parse_item(self, item, feature, **kwargs):
        if feature["properties"]["user_properties"].get("closed", False):
            return
        if item["name"].startswith("RSG Group GmbH"):
            return  # Head Office
        if "COMING SOON" in item["name"].upper():
            return

        brand_id = feature["properties"]["types"][0]
        if brand_id in ["GG", "franchise"] or item["name"].startswith("Gold's Gym"):
            return  # GoldsGymSpider

        if brand := self.BRANDS.get(brand_id):
            item.update(brand)
        elif item["name"].startswith("McFIT"):
            item.update(self.MC_FIT)
        elif item["name"].startswith("High5"):
            item.update(self.HIGH_5)
        elif item["name"].startswith("John Reed"):
            item.update(self.JOHN_REED)

        apply_category(Categories.GYM, item)
        if item["name"].startswith("RE-OPENING SOON: "):
            item["name"] = item["name"].removeprefix("RE-OPENING SOON: ")
            set_temporarily_closed(item)
        elif item["name"].startswith("OPENING SOON: "):
            item["name"] = item["name"].removeprefix("OPENING SOON: ")
            item.pop("opening_hours", None)
            set_planned(item)
        yield item
