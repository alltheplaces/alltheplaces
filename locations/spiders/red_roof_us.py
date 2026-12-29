from datetime import datetime
from typing import Any, Iterable

import chompjs
from scrapy.http import Response
from scrapy.spiders import SitemapSpider

from locations.categories import Categories, Drink, Extras, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.items import Feature
from locations.react_server_components import parse_rsc
from locations.structured_data_spider import StructuredDataSpider

BRANDS = {
    "RRI": {"brand": "Red Roof Inn", "brand_wikidata": "Q7304949"},
    "RRIPLUS": {"brand": "Red Roof PLUS+"},
    "REDCOLLECT": {"brand": "Red Collection"},
    "HTS": {"brand": "HomeTowne Studios", "brand_wikidata": "Q109868848"},
}


def get_time_from_iso(s):
    if s:
        return datetime.fromisoformat(s).strftime("%H:%M")
    else:
        return None


class RedRoofUSSpider(SitemapSpider, StructuredDataSpider):
    name = "red_roof_us"
    item_attributes = {"brand_wikidata": "Q7304949"}
    sitemap_urls = ["https://www.redroof.com/sitemap.xml"]
    sitemap_rules = [(r"^https://www.redroof.com/[\w/]*property/\w{2}/[\w-]+/(\w+)$", "parse")]
    wanted_types = ["Hotel"]
    drop_attributes = {"opening_hours"}  # These are the breakfast hours.
    search_for_facebook = False
    search_for_twitter = False

    def parse(self, response: Response, **kwargs: Any) -> Any:
        scripts = response.xpath("//script[starts-with(text(), 'self.__next_f.push')]/text()").getall()
        objs = [chompjs.parse_js_object(s) for s in scripts]
        rsc = "".join([s for n, s in objs]).encode()
        data = dict(parse_rsc(rsc))

        pms_data = DictParser.get_nested_key(data, "pmsData")
        if not pms_data:
            # Some requests get the new site design, which only has JSON-LD without coordinates.
            yield from self.parse_sd(response)
            return

        item = DictParser.parse(pms_data)
        item.update(BRANDS.get(pms_data["brand"], {}))
        if pms_data["brand"] != "HTS":
            # NSI has no entry for the Red Roof hotels in Canada.
            apply_category(Categories.HOTEL, item)
        item["extras"]["check_in"] = get_time_from_iso(pms_data["checkInTime"])
        item["extras"]["check_out"] = get_time_from_iso(pms_data["checkOutTime"])
        item["name"] = pms_data["description"]
        item["addr_full"] = pms_data["displayAddressWithZip"]
        item["extras"]["fax"] = pms_data["faxNumber"]
        item["ref"] = pms_data["propertyId"]
        item["street_address"] = pms_data["street1"]
        if pms_data["propertyName"] != pms_data["description"]:
            item["branch"] = pms_data["propertyName"]
        item["website"] = response.url

        if cms := DictParser.get_nested_key(data, "cmsData"):
            cms_data = cms["componentContent"]
            if property_image := cms_data.get("propertyImage"):
                item["image"] = property_image["image"]["originalUrl"]
            del cms_data["roomDetails"]
            amenities = set(DictParser.iter_matching_keys(cms_data, "key"))
            apply_yes_no(Extras.WHEELCHAIR, item, "AdaAccessibleRooms" in amenities)
            apply_yes_no(Extras.TOILETS_WHEELCHAIR, item, "AccessiblePublicRestrooms" in amenities)
            apply_yes_no(Extras.ATM, item, "Atm" in amenities)
            apply_yes_no(Extras.SWIMMING_POOL, item, "IndoorPool" in amenities or "Pool" in amenities)
            apply_yes_no(Extras.PICNIC_TABLES, item, "PicnicArea" in amenities)
            apply_yes_no(Drink.COFFEE, item, "FreeCoffeeLobby" in amenities)
            apply_yes_no(
                Extras.BREAKFAST,
                item,
                not amenities.isdisjoint({"FreeHotBreakfast", "FreeContinentalBreakfast", "FreeGrabGoBreakfast"}),
            )
            apply_yes_no(Extras.WIFI, item, "FreeWifi" in amenities or "VerifiedWifi" in amenities)
            apply_yes_no(
                Extras.PETS_ALLOWED,
                item,
                not amenities.isdisjoint(
                    {"PetsOnly1Allowed", "PetsUpto2Allowed", "PetsUpto3Allowed", "PetsUpto4Allowed"}
                ),
                "PetsNotAllowed" not in amenities,
            )
            if "SmokeFree" in amenities:
                apply_yes_no(Extras.SMOKING, item, False, False)

        yield item

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = response.url.rsplit("/", 1)[1].upper()
        for brand in BRANDS.values():
            if item["name"].startswith(brand["brand"]):
                item.update(brand)
        if not item["ref"].startswith("HTS"):
            apply_category(Categories.HOTEL, item)
        item["image"] = DictParser.get_nested_key(ld_data["image"], "url")
        item["extras"]["check_in"] = ld_data["checkinTime"].removesuffix(":00")
        item["extras"]["check_out"] = ld_data.get("checkoutTime", "").removesuffix(":00")
        apply_yes_no(Extras.PETS_ALLOWED, item, ld_data["petsAllowed"], False)
        yield item
