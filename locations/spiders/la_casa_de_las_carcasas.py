from typing import Iterable

from locations.categories import Categories, apply_category
from locations.country_utils import CountryUtils
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.storefinders.storemapper import StoremapperSpider


class LaCasaDeLasCarcasasSpider(StoremapperSpider):
    name = "la_casa_de_las_carcasas"
    item_attributes = {"brand": "La Casa de las Carcasas", "brand_wikidata": "Q127275290"}
    drop_attributes = {"website"}
    company_id = "33747-4AsOaVgWvn2ItT2p"
    country_utils = CountryUtils()

    def parse_item(self, item: Feature, location: dict) -> Iterable[Feature]:
        apply_category(Categories.SHOP_MOBILE_PHONE_ACCESSORIES, item)
        item["country"] = self.country_utils.country_code_from_url(item["website"])
        store_name = location["name"]
        if store_name.lower().startswith("la casa de las carcasas"):
            if branch := store_name[len("la casa de las carcasas") :].strip(" -"):
                item["branch"] = branch
                item.pop("name", None)
        oh = OpeningHours()
        for day_time in location.get("store_business_hours"):
            open_time = day_time.get("open_time")
            close_time = day_time.get("close_time")
            oh.add_range(day=DAYS_FULL[int(day_time.get("week_day")) - 1], open_time=open_time, close_time=close_time)
        item["opening_hours"] = oh
        yield item
