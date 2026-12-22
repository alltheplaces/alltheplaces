from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Extras, Fuel, PaymentMethods, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.pipelines.address_clean_up import merge_address_lines


class GscaltexKRSpider(Spider):
    name = "gscaltex_kr"
    item_attributes = {"brand_wikidata": "Q624012"}
    start_urls = ["https://www.gscenergyplus.com/static/epweb/map.json"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in response.json()["siteList"]:
            item = Feature()
            item["ref"] = location["siteCd"]
            item["branch"] = location["siteNm"]
            item["phone"] = location["telNo"]
            item["postcode"] = location["zipNo"]
            address = location["detAddr"]
            if address and address.startswith(location["zipAddr"]):
                item["addr_full"] = address
            else:
                item["addr_full"] = merge_address_lines([location["zipAddr"], address])
            item["lat"] = location["lat"]
            item["lon"] = location["longi"]

            open_time, close_time = location["businsFrTm"], location["businsToTm"]
            if open_time and close_time and (close_time == "0000" or open_time < close_time):
                oh = OpeningHours()
                oh.add_days_range(DAYS, f"{open_time[:2]}:{open_time[2:]}", f"{close_time[:2]}:{close_time[2:]}")
                if oh.day_hours:
                    item["opening_hours"] = oh

            apply_yes_no(Extras.CAR_WASH, item, location["carWashYn"] == "Y")
            apply_yes_no("self_service", item, location["selfYn"] == "Y")
            apply_yes_no(Fuel.LPG, item, location["lpgYn"] == "Y")

            apply_yes_no(PaymentMethods.KAKAO_PAY, item, location["kakaoPayYn"] == "Y")
            apply_yes_no(PaymentMethods.NAVER_PAY, item, location["naverPayYn"] == "Y")
            apply_yes_no(PaymentMethods.PAYCO, item, location["paycoYn"] == "Y")
            apply_yes_no(PaymentMethods.ZERO_PAY, item, location["zeroPayYn"] == "Y")

            apply_category(Categories.FUEL_STATION, item)

            # TODO: location["siteSxnCd"]

            yield item
