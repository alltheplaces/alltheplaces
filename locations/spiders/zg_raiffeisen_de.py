import re
from typing import Iterable

from scrapy.http import TextResponse
from unidecode import unidecode

from locations.categories import Categories, apply_category
from locations.items import Feature
from locations.storefinders.uberall import UberallSpider


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", unidecode(value).lower()).strip("-")


class ZgRaiffeisenDESpider(UberallSpider):
    """Spider for ZG Raiffeisen agrarian stores (Germany).
    Closes #7034
    """

    name = "zg_raiffeisen_de"
    key = "ooHwNN7SQvTWSMqR5bn1F1G0aGuTSu"
    CATEGORIES = {
        1467934: Categories.SHOP_AGRARIAN,  # Agrar
        1467940: Categories.SHOP_AGRARIAN,  # Technik
        1467946: Categories.OFFICE_COMPANY,  # Head office
        1467949: Categories.SHOP_DOITYOURSELF,  # Baustoffe
        1467952: Categories.FUEL_STATION,  # Energie
        1467954: Categories.SHOP_GARDEN_CENTRE,  # Markt
    }

    def post_process_item(self, item: Feature, response: TextResponse, location: dict) -> Iterable[Feature]:
        item["website"] = "https://www.zg-raiffeisen.de/standorte#!/l/{}/{}/{}".format(
            slugify(location["city"]), slugify(location["streetAndNumber"]), location["id"]
        )

        if location["businessId"] == 1467952 and "Tankstelle" not in location["name"]:
            apply_category(Categories.OFFICE_COMPANY, item)
        elif category := self.CATEGORIES.get(location["businessId"]):
            apply_category(category, item)
        if location["businessId"] == 1467940:
            item["extras"]["agrarian"] = "machine_parts"

        if location["name"].startswith("Stark "):
            item["brand"] = "STARK"
        elif location["name"].startswith("Trèfle Vert "):
            item["brand"] = item["name"] = "Trèfle Vert"
            item["branch"] = location["name"].removeprefix("Trèfle Vert ").title()
        else:
            item["brand"] = "ZG Raiffeisen"
            item["brand_wikidata"] = "Q136135"

        yield item
