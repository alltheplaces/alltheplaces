from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS, DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BeggarsPizzaUSSpider(JSONBlobSpider):
    name = "beggars_pizza_us"
    item_attributes = {"brand": "Beggars Pizza", "brand_wikidata": "Q113946029"}
    start_urls = ["https://brickoven.beggarspizza.com/api/locations?pLevel=5"]
    locations_key = "data"
    name_is_branch = True

    def pre_process_data(self, feature: dict) -> None:
        feature.update(feature.pop("AddressBlock"))
        feature.update(feature.pop("LocationCoordinates"))
        feature["street_address"] = feature.pop("street")

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["website"] = "https://www.beggarspizza.com/locations/{}".format(feature["SEO"]["slug"])

        for block in feature["LocationSingleDynamicZone"]:
            if block["__component"] == "react.location-details":
                oh = OpeningHours()
                for day, day_name in zip(DAYS, DAYS_FULL):
                    open_time, close_time = (
                        block["DailyHours"][0][f"{day_name}Hours"].upper().replace("–", "-").split("-")
                    )
                    oh.add_range(day, open_time.strip(), close_time.strip(), time_format=["%I:%M %p", "%I:%M%p"])
                item["opening_hours"] = oh
                break

        apply_category(Categories.RESTAURANT, item)
        yield item
