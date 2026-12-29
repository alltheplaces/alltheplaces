from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class KwalitariaNLSpider(JSONBlobSpider):
    name = "kwalitaria_nl"
    item_attributes = {"brand": "Kwalitaria", "brand_wikidata": "Q108923597"}
    start_urls = [
        "https://api.kwalitaria.nl/api/catalog/vue_storefront_kwalitaria/store/_search?size=500&from=0&response_format=compact&request=%7B%22query%22%3A%7B%22bool%22%3A%7B%22must%22%3A%5B%7B%22match%22%3A%7B%22is_panic_mode_active%22%3Afalse%7D%7D%5D%2C%22must_not%22%3A%5B%7B%22terms%22%3A%7B%22store_id%22%3A%5B%22359997%22%2C%22359999%22%2C%22010121%22%5D%7D%7D%5D%2C%22filter%22%3A%5B%7B%22geo_distance%22%3A%7B%22distance%22%3A%22500km%22%2C%22location%22%3A%7B%22lat%22%3A52.1%2C%22lon%22%3A5.3%7D%7D%7D%5D%7D%7D%7D"
    ]
    locations_key = "hits"
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["branch"] = item["branch"].removeprefix("Kwalitaria ")
        item["street_address"] = f"{item.pop('street')} {feature['number']}"
        item["website"] = "https://www.kwalitaria.nl/vestiging" + feature["url"]

        oh = OpeningHours()
        for day in feature["open_times"]:
            if day["open_from"]:
                oh.add_range(DAYS[day["day_of_week_iso"] - 1], day["open_from"], day["open_to"])
            else:
                oh.set_closed(DAYS[day["day_of_week_iso"] - 1])
        item["opening_hours"] = oh

        methods = {method["description"] for method in feature.get("delivery_methods", []) if method["is_active"]}
        apply_yes_no(Extras.TAKEAWAY, item, "Pickup" in methods)
        apply_yes_no(Extras.DELIVERY, item, "Delivery" in methods)
        apply_category(Categories.FAST_FOOD, item)
        yield item
