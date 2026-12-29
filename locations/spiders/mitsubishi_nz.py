from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.dict_parser import DictParser
from locations.hours import OpeningHours
from locations.pipelines.address_clean_up import merge_address_lines


class MitsubishiNZSpider(Spider):
    name = "mitsubishi_nz"
    item_attributes = {
        "brand": "Mitsubishi",
        "brand_wikidata": "Q36033",
    }
    start_urls = ["https://www.mmnz.co.nz/api/dealers"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for dealer in response.json():
            item = DictParser.parse(dealer)
            item["addr_full"] = merge_address_lines(
                [dealer["addressOne"], dealer["addressTwo"], dealer["addressThree"]]
            )
            item["city"] = dealer["area"]
            item["state"] = dealer["location"]
            item["website"] = response.urljoin(dealer["link"])
            item["lat"] = dealer["locationY"]
            item["lon"] = dealer["locationX"]
            for dept in dealer["services"].split(","):
                if dept == "new":
                    sales_item = item.deepcopy()
                    sales_item["phone"] = dealer["phoneNewSales"] or dealer["phone"]
                    sales_item["ref"] = str(sales_item["ref"]) + "-SALES"
                    sales_item["opening_hours"] = self.parse_opening_hours(dealer["salesOpeningHours"])
                    apply_category(Categories.SHOP_CAR, sales_item)
                    yield sales_item
                elif dept == "service":
                    service_item = item.deepcopy()
                    service_item["phone"] = dealer["phoneService"] or dealer["phone"]
                    service_item["email"] = dealer["emailServiceDept"]
                    service_item["ref"] = str(service_item["ref"]) + "-SERVICE"
                    service_item["opening_hours"] = self.parse_opening_hours(dealer["serviceOpeningHours"])
                    apply_category(Categories.SHOP_CAR_REPAIR, service_item)
                    yield service_item
                elif dept == "parts":
                    spare_parts_item = item.deepcopy()
                    spare_parts_item["phone"] = dealer["phoneParts"] or dealer["phone"]
                    spare_parts_item["email"] = dealer["emailPartsDept"]
                    spare_parts_item["ref"] = str(spare_parts_item["ref"]) + "-SPARE_PARTS"
                    apply_category(Categories.SHOP_CAR_PARTS, spare_parts_item)
                    yield spare_parts_item

    def parse_opening_hours(self, opening_hours: list):
        oh = OpeningHours()
        for day_time in opening_hours:
            open_time = str(day_time["opens"])[:-2] + ":" + str(day_time["opens"])[-2:]
            close_time = str(day_time["closes"])[:-2] + ":" + str(day_time["closes"])[-2:]
            day = day_time["title"]
            oh.add_range(day=day, open_time=open_time, close_time=close_time)
        return oh
