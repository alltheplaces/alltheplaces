from typing import Iterable

from scrapy.http import Response

from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.json_blob_spider import JSONBlobSpider


class BankSinopacTWSpider(JSONBlobSpider):
    name = "bank_sinopac_tw"
    item_attributes = {"brand": "永豐商業銀行", "brand_wikidata": "Q11132721"}
    start_urls = [
        "https://bank.sinopac.com/search/BranchListJson.ashx?callback=callForJsonp5",
        "https://mma.sinopac.com/Share/CustomerService/ATMListJsonNew.ashx?QueryType=1",
    ]

    def post_process_item(self, item: Feature, response: Response, feature: dict) -> Iterable[Feature]:
        if item["lat"] and item["lon"] and abs(float(item["lat"])) > 90:
            item["lat"], item["lon"] = item["lon"], item["lat"]

        if "Branch" in response.url:
            item["addr_full"] = feature["vicinity"]
            item["branch"] = item.pop("name", None)
            apply_category(Categories.BANK, item)
        elif "ATM" in response.url:
            item.pop("name", None)
            item["branch"] = feature.get("location")
            apply_category(Categories.ATM, item)
            apply_yes_no(Extras.CASH_IN, item, feature.get("saving") == "1")
            if feature.get("sATM_24_service") == "24小時服務":
                oh = OpeningHours()
                oh.add_days_range(DAYS, "00:00", "23:59")
                item["opening_hours"] = oh
        yield item
