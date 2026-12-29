import json
import re
from typing import Any

from scrapy import Spider
from scrapy.http import Response

from locations.categories import Categories, apply_category
from locations.hours import DAYS, OpeningHours
from locations.items import Feature


class CapraboSpider(Spider):
    name = "caprabo"
    item_attributes = {"brand": "Caprabo", "brand_wikidata": "Q1980781"}
    start_urls = [
        "https://www.caprabo.com/system/modules/com.caprabo.mrmmccann.caprabocom.formatters/resources/js/localizador.js"
    ]

    def parse(self, response: Response, **kwargs: Any) -> Any:
        for location in json.loads(re.search(r"var json = (\[.*?\]);", response.text, re.DOTALL).group(1)):
            if location["tipo"] != "SUPERMERCADO":
                continue
            item = Feature()
            item["ref"] = location["ceco"]
            item["lat"] = float(location["latitud"].replace(",", "."))
            item["lon"] = float(location["longitud"].replace(",", "."))
            item["street_address"] = location["direccion"]
            item["city"] = location["municipio"]
            item["postcode"] = location["cp"]
            item["country"] = "AD" if location["cp"].startswith("AD") else "ES"

            name = location["nombre_web"]
            for sub_brand in ("RAPID", "ALIPROX"):
                if name.startswith(sub_brand):
                    item["name"] = sub_brand.title()
            if branch := name.removeprefix("CAPRABO ").removeprefix("RAPID ").removeprefix("ALIPROX "):
                if branch != name:
                    item["branch"] = branch

            oh = OpeningHours()
            for day, code in zip(DAYS, "lmxjvsd"):
                for session in (1, 2):
                    open_time = location[f"hora_{code}_ap_{session}"].strip()
                    close_time = location[f"hora_{code}_ci_{session}"].strip()
                    if open_time and close_time:
                        oh.add_range(day, open_time, close_time)
            item["opening_hours"] = oh

            apply_category(Categories.SHOP_SUPERMARKET, item)

            yield item
