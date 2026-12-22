from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider
from locations.pipelines.address_clean_up import merge_address_lines


class MezehUSSpider(JSONBlobSpider):
    name = "mezeh_us"
    item_attributes = {"brand": "Mezeh", "brand_wikidata": "Q130470118"}
    start_urls = ["https://mezeh-backend-production.azurewebsites.net/v1/store/olo/getStore"]
    name_is_branch = True

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["street_address"] = merge_address_lines([feature["streetaddress"], feature["streetaddress2"]])

        oh = OpeningHours()
        for calendar in feature["time"]["calendar"]:
            if calendar["type"] == "business":
                for day_range in calendar["ranges"]:
                    oh.add_range(sanitise_day(day_range["weekday"]), day_range["start"][9:], day_range["end"][9:])
        item["opening_hours"] = oh

        apply_yes_no(Extras.TAKEAWAY, item, feature.get("canpickup"))
        apply_yes_no(Extras.DRIVE_THROUGH, item, feature.get("supportsdrivethru"))
        apply_category(Categories.RESTAURANT, item)
        yield item
