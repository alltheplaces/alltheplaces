from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import OpeningHours
from locations.items import Feature
from locations.playwright_spider import PlaywrightSpider
from locations.settings import DEFAULT_PLAYWRIGHT_SETTINGS
from locations.structured_data_spider import StructuredDataSpider


class BricocashFRSpider(StructuredDataSpider, PlaywrightSpider):
    name = "bricocash_fr"
    item_attributes = {"brand": "Brico Cash", "brand_wikidata": "Q130474794"}
    start_urls = ["https://www.bricocash.fr/depots"]
    wanted_types = ["HomeAndConstructionBusiness"]
    drop_attributes = {"email"}
    custom_settings = DEFAULT_PLAYWRIGHT_SETTINGS

    def pre_process_data(self, ld_data: dict, **kwargs) -> None:
        ld_data["address"]["postalCode"] = str(ld_data["address"]["postalCode"]).zfill(5)

    def post_process_item(self, item: Feature, response: Response, ld_data: dict, **kwargs) -> Iterable[Feature]:
        item["ref"] = item["website"].rstrip("/").split("/")[-1]
        item["branch"] = item.pop("name").removeprefix("Brico Cash ")
        item.pop("image", None)

        # A weekday prefix in the time ("Sa 07:00") overrides dayOfWeek for that range and the unprefixed ones after it
        item["opening_hours"] = oh = OpeningHours()
        day = None
        previous_days = None
        for spec in ld_data["openingHoursSpecification"]:
            *prefix, opens = spec["opens"].split()
            if prefix:
                day = prefix[0]
            elif spec["dayOfWeek"] != previous_days:
                day = None
            previous_days = spec["dayOfWeek"]
            oh.add_days_range([day] if day else spec["dayOfWeek"], opens, spec["closes"])

        apply_category(Categories.SHOP_DOITYOURSELF, item)
        yield item
