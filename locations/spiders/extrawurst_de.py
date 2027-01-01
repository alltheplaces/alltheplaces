from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class ExtrawurstDESpider(JSONBlobSpider):
    name = "extrawurst_de"
    item_attributes = {"brand": "Extrawurst", "brand_wikidata": "Q109443803"}
    start_urls = ["https://www.extrawurst.info/wp-json/geodir/v2/places?per_page=100"]
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature["title"] = feature["title"]["rendered"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["street_address"] = item.pop("street")
        item["website"] = feature["link"]
        if feature["telefon"].replace("+49 ", "0") != "02351 962993":  # shared central number
            item["phone"] = feature["telefon"]
        if item["city"] in ["Innenstadt", "Eschhofen", "Sprendlingen", "Darmche"]:
            item["city"] = item["branch"]  # source has the district, the branch is the town
        item["state"] = item["state"].replace("North Rhine-Westphalia", "Nordrhein-Westfalen")

        if business_hours := feature["business_hours"]:
            item["opening_hours"] = OpeningHours()
            for day in business_hours["rendered"]["days"].values():
                if day["closed"]:
                    item["opening_hours"].set_closed(day["day"])
                    continue
                for slot in day["slots"]:
                    item["opening_hours"].add_range(day["day"], *slot["slot"].split("-"))

        apply_category(Categories.FAST_FOOD, item)
        yield item
