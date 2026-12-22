import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.brand_utils import extract_located_in
from locations.categories import Categories, Extras, apply_category, apply_yes_no
from locations.hours import DAYS, OpeningHours
from locations.items import Feature
from locations.spiders.colruyt import ColruytSpider
from locations.spiders.e_leclerc import ELeclercSpider
from locations.spiders.shell import ShellSpider
from locations.spiders.total_energies import TotalEnergiesSpider


class BilLUSpider(Spider):
    name = "bil_lu"
    item_attributes = {"brand": "BIL", "brand_wikidata": "Q2883404"}
    LOCATED_IN_MAPPINGS = [
        (["Shell"], ShellSpider.item_attributes),
        (["Station Total"], TotalEnergiesSpider.BRANDS["tot"]),
        (["Cactus"], {"brand": "Cactus", "brand_wikidata": "Q466918"}),
        (["E.Leclerc"], ELeclercSpider.item_attributes),
        (["Match"], {"brand": "Match", "brand_wikidata": "Q513977"}),
        (["Colruyt"], ColruytSpider.item_attributes),
        (["Kinepolis"], {"brand": "Kinepolis", "brand_wikidata": "Q1741993"}),
        (["Aéroport de Luxembourg"], {"name": "Aéroport de Luxembourg", "brand_wikidata": "Q872186"}),
    ]
    start_urls = ["https://www.bil.com/fr/aide-et-contact.html"]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(response.xpath('//*[@data-init="map"]/@data-json').get())["branches"]:
            if location["address"]["country"] != "Luxembourg":
                continue
            item = Feature()
            item["ref"] = location["id"]
            item["branch"] = re.sub(r"^(?:ATM|Bancomat)\s+-\s+", "", location["name"])
            item["street_address"] = location["address"]["street"]
            item["city"] = location["address"]["city"]
            item["postcode"] = location["address"]["postalCode"]
            item["country"] = location["address"]["country"]
            item["lat"] = location.get("latitude")
            item["lon"] = location.get("longitude")
            item["image"] = location.get("imageUrl")
            # The source gives a single corporate number for all branches, omit it.

            facilities = location["facilities"]
            apply_yes_no(Extras.WHEELCHAIR, item, "BIL_Wheelchair" in facilities)

            if location["subType"] == "BIL_Agence":
                item["opening_hours"] = self.parse_opening_hours(location.get("openingHours", []))
                apply_category(Categories.BANK, item)
                apply_yes_no(Extras.ATM, item, "BIL_WithdrawEUR" in facilities)
            else:
                apply_category(Categories.ATM, item)
                apply_yes_no(Extras.CASH_IN, item, "BIL_Cashdeposit" in facilities)
                for currency in ("EUR", "USD", "GBP", "CHF"):
                    if f"BIL_Withdraw{currency}" in facilities:
                        item["extras"][f"currency:{currency}"] = "yes"
                item["located_in"], item["located_in_wikidata"] = extract_located_in(
                    item["branch"], self.LOCATED_IN_MAPPINGS, self
                )

            yield item

    @staticmethod
    def parse_opening_hours(opening_hours: list[dict]) -> OpeningHours:
        oh = OpeningHours()
        for day_rule in opening_hours:
            for slot in day_rule["slots"]:
                oh.add_range(DAYS[day_rule["day"] - 1], slot["open"], slot["close"])
        return oh
