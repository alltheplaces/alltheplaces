import json
from typing import Any

from scrapy import Spider
from scrapy.http import FormRequest, Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class EspaceAubadeFRSpider(Spider):
    name = "espace_aubade_fr"
    item_attributes = {"name": "Espace Aubade", "brand_wikidata": "Q126620187"}
    start_urls = ["https://www.espace-aubade.fr/stores/json"]

    def parse(self, response: Response) -> Any:
        for store in response.json():
            item = Feature()
            item["ref"] = store["id"]
            item["lat"] = store["latitude"]
            item["lon"] = store["longitude"]
            item["branch"] = store["label"]
            item["street_address"] = merge_address_lines([store["street"], store["street_2"]])
            item["postcode"] = store["city_code"]
            item["city"] = store["city_label"]
            item["phone"] = store["phone"]
            apply_category(Categories.SHOP_BATHROOM_FURNISHING, item)
            yield FormRequest(
                "https://www.espace-aubade.fr/stores/location",
                formdata={"id": store["id"], "lat": str(store["latitude"]), "lng": str(store["longitude"])},
                callback=self.parse_store,
                cb_kwargs={"item": item},
            )

    def parse_store(self, response: Response, item: Feature) -> Any:
        store = response.json()["data"][0]["data"]
        # "business_hours" (back-office hours) is also present but not used; "opening_hours" is the showroom's
        hours = json.loads(store["opening_hours"])
        if isinstance(hours, dict):
            oh = OpeningHours()
            for day, ranges in hours.items():
                for start, end in (r.split(" - ") for r in ranges.split(",")):
                    oh.add_range(DAYS[int(day) - 1], start, end)
            item["opening_hours"] = oh
        item["email"] = store["email"] or None
        yield item
