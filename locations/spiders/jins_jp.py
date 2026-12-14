from datetime import date
from typing import Iterable

from scrapy import Request
from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_FULL, OpeningHours
from locations.items import Feature
from locations.storefinders.mapion import MapionSpider


class JinsJPSpider(MapionSpider):
    name = "jins_jp"
    item_attributes = {"brand": "JINS", "brand_wikidata": "Q11308974", "name": "JINS"}
    api_group = "jins_shop"

    def make_api_request(self, page: int) -> Request:
        # PoiWithin is not enabled for this group, PoiAttr lists every store. Coordinates are WGS 84.
        return Request(
            f"https://lbs.mapion.co.jp/map/uc/PoiAttr?grp={self.api_group}&json=1&entref=1&poi_status=1&start={page}&pm={self.api_page_size}",
            cb_kwargs={"page": page},
            callback=self.parse_api,
        )

    def post_process_item(self, item: Feature, data: dict, response: Response) -> Iterable[Feature]:
        # store_type_03 is RIM, another concept
        if data["store_type"] == "store_type_03":
            return
        if (opening := data.get("newopen_date")) and date.fromisoformat(opening[:10]) > date.today():
            return
        item["branch"] = item.pop("name").removeprefix("JINS ").removesuffix("店")
        item["extras"]["branch:ja-Hira"] = data["poi_name_yomi"].removeprefix("じんず ").removesuffix("てん")
        item["website"] = data["shop_url"]
        item["opening_hours"] = OpeningHours()
        for day in DAYS_FULL:
            item["opening_hours"].add_range(
                day,
                data.get(f"open_time_{day.lower()}"),
                data.get(f"close_time_{day.lower()}"),
                ["%H:%M:%S", "%H:%M"],
            )
        apply_yes_no(Extras.PARKING, item, data.get("service_cond_04") == "1")
        apply_yes_no(Extras.DUTY_FREE, item, data.get("service_cond_05") == "1")
        apply_category(Categories.SHOP_OPTICIAN, item)
        yield item
