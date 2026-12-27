import re
from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS_WEEKDAY, DAYS_WEEKEND, OpeningHours
from locations.items import Feature
from locations.storefinders.mapion import MapionSpider


class ChibaBankJPSpider(MapionSpider):
    name = "chiba_bank_jp"
    item_attributes = {"brand": "千葉銀行", "brand_wikidata": "Q1071712"}
    allowed_domains = ["lbs.mapion.co.jp"]
    api_group = "chibabank"
    website_template = "https://sasp.mapion.co.jp/b/chibabank/info/{}/"

    def post_process_item(self, item: Feature, data: dict, response: Response) -> Iterable[Feature]:
        # Relocated branches share the premises of a host branch, which has its own location.
        if re.search(r"(支店|営業部)内[）)]", data["full_address"]):
            return

        item["name"] = "千葉銀行"
        item["branch"] = data.get("name")

        oh = OpeningHours()
        if data.get("store_kind") == "2":
            self.add_hours(oh, DAYS_WEEKDAY, data.get("week_atm"))
            self.add_hours(oh, ["Sa"], data.get("sat_atm"))
            self.add_hours(oh, ["Su"], data.get("sun_atm"))
            apply_category(Categories.ATM, item)
        elif (
            data.get("store_kind") == "0" and data.get("foreign_flg") == "1"
        ):  # foreign exchange counter, no opening hours in data.
            item.set_tag("branch:ja-Hira", data.get("poi_name_yomi").removeprefix("（").removesuffix("）"))
            apply_category(Categories.BUREAU_DE_CHANGE, item)
        else:
            self.add_hours(oh, DAYS_WEEKDAY, data.get("week_time"))
            self.add_hours(oh, DAYS_WEEKEND, data.get("holi_time"))
            oh_atm = OpeningHours()
            self.add_hours(oh_atm, DAYS_WEEKDAY, data.get("week_atm"))
            self.add_hours(oh_atm, ["Sa"], data.get("sat_atm"))
            self.add_hours(oh_atm, ["Su"], data.get("sun_atm"))
            if oh_atm:
                apply_yes_no(Extras.ATM, item, oh_atm)
                item.set_tag("opening_hours:atm", oh_atm.as_opening_hours())
            item.set_tag("branch:ja-Hira", data.get("poi_name_yomi").removeprefix("（").removesuffix("）"))
            item.set_tag("branch:en", data.get("poi_name_yomi_en").removesuffix(" Branch"))
            apply_yes_no(Extras.WHEELCHAIR, item, data.get("wheelchair_flg") == "1")
            apply_yes_no(Extras.PARKING, item, data.get("parking_flg") == "1")
            apply_category(Categories.BANK, item)
        if oh:
            item["opening_hours"] = oh

        yield item

    @staticmethod
    def add_hours(oh: OpeningHours, days: list[str], time_range: str | None):
        if not time_range:
            return
        monday_time_range = None
        if "Mo" in days and (match := re.search(r"※月曜日は(.+)", time_range)):
            monday_time_range = match.group(1)
            time_range = time_range[: match.start()]
            days = [day for day in days if day != "Mo"]
        for segment in re.split(r"<br\s*/?>", time_range.replace("：", ":")):
            if hours := re.match(r"(\d{1,2}:\d{2})[~〜～](\d{1,2}:\d{2})", segment.strip()):
                open_time = f"{hours.group(1)}"
                close_time = f"{hours.group(2)}"
                oh.add_days_range(days, open_time, close_time)
        if monday_time_range:
            ChibaBankJPSpider.add_hours(oh, ["Mo"], monday_time_range)
