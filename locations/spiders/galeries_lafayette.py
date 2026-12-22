from typing import Iterable

from scrapy.http import TextResponse

from locations.categories import Categories, apply_category
from locations.hours import DAYS_FR, OpeningHours, sanitise_day
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class GaleriesLafayetteSpider(JSONBlobSpider):
    name = "galeries_lafayette"
    item_attributes = {"brand": "Galeries Lafayette", "brand_wikidata": "Q3094686"}
    start_urls = ["https://sapapi.galerieslafayette.com/occ/v2/gl-fr/stores?fields=FULL&pageSize=100&lang=fr"]
    locations_key = "stores"
    needs_json_request = True
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def post_process_item(self, item: Feature, response: TextResponse, feature: dict) -> Iterable[Feature]:
        item["ref"] = item.pop("name")
        item["branch"] = (
            feature["displayName"].removeprefix("Magasin ").removeprefix("Galeries Lafayette ").removeprefix("- ")
        )
        item["phone"] = feature["address"]["phone"]
        # The API's own url field is malformed.
        item["website"] = f"https://www.galerieslafayette.com/m/{feature['name']}"
        if feature["storeImages"]:
            item["image"] = response.urljoin(feature["storeImages"][0]["url"])

        item["opening_hours"] = OpeningHours()
        for day in feature["openingHours"]["weekDayOpeningList"]:
            if day["closed"]:
                item["opening_hours"].set_closed(sanitise_day(day["weekDay"], DAYS_FR))
            else:
                item["opening_hours"].add_range(
                    sanitise_day(day["weekDay"], DAYS_FR),
                    day["openingTime"]["formattedHour"],
                    day["closingTime"]["formattedHour"],
                )
        apply_category(Categories.SHOP_DEPARTMENT_STORE, item)
        yield item
