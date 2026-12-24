from locations.items import set_planned
from locations.storefinders.storepoint import StorepointSpider


class Round1USSpider(StorepointSpider):
    name = "round1_us"
    item_attributes = {"brand": "Round1", "brand_wikidata": "Q11346634"}
    key = "16026f2c5ac3c7"

    def parse_item(self, item, location: {}, **kwargs):
        item["branch"] = " ".join(item.pop("name").replace("<br>", "").split())
        if " / Coming Soon " in item["branch"]:
            item["branch"] = item["branch"].replace(" / Coming Soon ", " ")
            set_planned(item)
        yield item
