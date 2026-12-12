from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_HU, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.spiders.hyundai_kr import HYUNDAI_SHARED_ATTRIBUTES


class HyundaiHUSpider(JSONBlobSpider):
    name = "hyundai_hu"
    item_attributes = HYUNDAI_SHARED_ATTRIBUTES
    start_urls = ["https://hyundai.hu/wp-json/wp/v2/dealers/?per_page=100"]
    # dealer-type 6 is "Márkakereskedések" (dealerships), 7 is "Márkaszervizek" (service centres).
    DEALER_TYPES = {6: ("Sales", Categories.SHOP_CAR), 7: ("Service", Categories.SHOP_CAR_REPAIR)}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        acf = feature["acf"]
        item["branch"] = item.pop("name")["rendered"]
        item["addr_full"] = acf["address"]
        item["lat"] = acf["latitude"]
        # One dealer's longitude has a trailing comma, e.g. "21.5976919,".
        item["lon"] = acf["longitude"].rstrip(",")
        item["website"] = feature["link"]
        hours = {}
        for element in acf["data_elements"]:
            match element["acf_fc_layout"]:
                case "phone" | "dealer-phone" if not item.get("phone"):
                    # Keep the first number; some carry a note, e.g. "+36 82 526 250 (Központi)".
                    item["phone"] = element["phone_number"].split(" (")[0]
                case "email" | "dealer-email":
                    item["email"] = element["email_address"]
                case "opening_hours":
                    # Some dealers list showroom ("Szalon") and workshop ("Szerviz") hours separately,
                    # sometimes followed by a vehicle inspection station ("Műszaki vizsgaállomás").
                    sales, _, service = element["text"].split("Műszaki vizsgaállomás")[0].partition("Szerviz")
                    hours = {"Sales": sales, "Service": service or sales}

        for dealer_type in feature["dealer-type"]:
            suffix, category = self.DEALER_TYPES[dealer_type]
            dealer = item.deepcopy()
            dealer["ref"] = f"{item['ref']}_{suffix}"
            if suffix in hours:
                dealer["opening_hours"] = OpeningHours()
                dealer["opening_hours"].add_ranges_from_string(hours[suffix], days=DAYS_HU)
            apply_category(category, dealer)
            yield dealer
