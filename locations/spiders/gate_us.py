import csv
from io import StringIO
from typing import Any, Iterable

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, Fuel, apply_category, apply_yes_no
from locations.dict_parser import DictParser
from locations.items import Feature


class GateUSSpider(Spider):
    name = "gate_us"
    item_attributes = {"brand": "GATE", "brand_wikidata": "Q5526991"}
    start_urls = ["https://www.mygatestore.com/wp-content/themes/gate/data/data.csv"]

    def parse(self, response: Response, **kwargs: Any) -> Iterable[Feature]:
        for row in csv.DictReader(StringIO(response.text)):
            item = DictParser.parse(row)
            item["street_address"] = item.pop("addr_full", None)
            item["ref"] = item.pop("name").removeprefix("GATE Store #")
            fuels = row["FuelTypes"].split(", ")
            apply_yes_no(Fuel.GASOLINE, item, "Regular" in fuels, False)
            apply_yes_no(Fuel.DIESEL, item, "Diesel" in fuels, False)
            apply_yes_no(Fuel.ETHANOL_FREE, item, "E-Free" in fuels, False)
            apply_yes_no(Fuel.E85, item, "E-85" in fuels, False)
            apply_category(Categories.FUEL_STATION, item)
            apply_category(Categories.SHOP_CONVENIENCE, item)
            yield item
