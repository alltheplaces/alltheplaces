from typing import Iterable

import chompjs
from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.mazda_jp import MAZDA_SHARED_ATTRIBUTES


class MazdaBWNAZASpider(JSONBlobSpider):
    name = "mazda_bw_na_za"
    item_attributes = MAZDA_SHARED_ATTRIBUTES
    start_urls = ["https://www.mazda.co.za/forms/find-a-dealer/"]

    def extract_json(self, response: TextResponse) -> list[dict]:
        return chompjs.parse_js_object(response.text.split("var dealers = ", 1)[1], json_params={"strict": False})

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature["name"] == "Sentracor Mazda Ladysmith":  # Same workshop as "Mazda Ladysmith"
            return
        item["branch"] = item.pop("name").removeprefix("Mazda ")
        item["phone"] = feature["contact"]
        if feature["website"].startswith("www."):
            item["website"] = "https://" + feature["website"]
        apply_yes_no(Extras.VEHICLE_CAR_PARTS_SALES, item, "Parts" in feature["offerings"])

        for offering, category in {"Sales": Categories.SHOP_CAR, "Service": Categories.SHOP_CAR_REPAIR}.items():
            if offering in feature["offerings"]:
                dealer = item.deepcopy()
                dealer["ref"] = f"{feature['name']}-{offering}"
                apply_category(category, dealer)
                yield dealer
