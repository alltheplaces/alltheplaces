from typing import Any
from urllib.parse import quote

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, Fuel, apply_category, apply_yes_no
from locations.items import Feature


class EgOnTheMoveGBSpider(Spider):
    name = "eg_on_the_move_gb"
    item_attributes = {"brand": "EG On the Move", "brand_wikidata": "Q130223576"}
    start_urls = ["https://eg-otm.com/api/sites"]
    custom_settings = {"ROBOTSTXT_OBEY": False}

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json():
            brands = location["Brands"].split(", ")
            if not (("EGOTM" in brands or "EGOTM2" in brands) and "PFS" in brands):
                continue

            item = Feature()
            item["ref"] = location["SiteCode"]
            item["branch"] = location["SiteName"]
            item["city"] = location["City"]
            item["country"] = location["Country"]
            item["lat"] = location["SiteLatitude"]
            item["lon"] = location["SiteLongitude"]
            item["addr_full"] = location["FullAddress"]
            item["state"] = location["Region"]
            item["website"] = "https://eg-otm.com/locations/{}/{}".format(quote(location["City"]), location["SiteCode"])

            apply_category(Categories.FUEL_STATION, item)
            facilities = (location["Facilities"] or "").split(", ")
            apply_yes_no(Extras.ATM, item, "ATM" in facilities)
            apply_yes_no(Extras.TOILETS, item, "Toilets" in facilities)
            apply_yes_no(Extras.CAR_WASH, item, "Car Wash" in facilities or "Jet Wash" in facilities)
            apply_yes_no(Extras.COMPRESSED_AIR, item, "Air/Water" in facilities)
            apply_yes_no(Extras.BABY_CHANGING_TABLE, item, "Baby Changing" in facilities)
            apply_yes_no(Fuel.ELECTRIC, item, "EV" in facilities)

            yield item
