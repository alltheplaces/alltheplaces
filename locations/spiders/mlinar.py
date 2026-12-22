from collections.abc import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class MlinarSpider(JSONBlobSpider):
    name = "mlinar"
    item_attributes = {"brand": "Mlinar", "brand_wikidata": "Q62082464"}
    start_urls = [
        "https://mlinar.hr/api/locations/country/HR/cities?lang=en&open_on_sunday=false&open_now=false",
        "https://mlinar.hr/api/locations/country/SI/cities?lang=en&open_on_sunday=false&open_now=false",
        "https://mlinar.hr/api/locations/country/BA/cities?lang=en&open_on_sunday=false&open_now=false",
    ]
    locations_key = "locations"

    def pre_process_data(self, feature: dict) -> None:
        feature["street_address"] = feature.pop("address")
        feature["country"] = feature["city"]["country"]["iso2"]
        feature["city"] = feature["city"]["city"]

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        if feature.get("gmb_place_id"):
            item["extras"]["ref:google:place_id"] = feature["gmb_place_id"]

        oh = OpeningHours()
        for day, ranges in zip(DAYS, feature["days"].values()):
            if ranges == "Closed":
                oh.set_closed(day)
            else:
                for time_range in ranges:
                    oh.add_range(day, time_range["od"], time_range["do"])
        if oh.day_hours:
            item["opening_hours"] = oh

        apply_category(Categories.SHOP_BAKERY, item)
        yield item
